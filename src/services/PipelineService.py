import uuid
import logging
from typing import Optional
from bson import ObjectId

from .BaseService import BaseService
from ..models.Enums import ResponseSignal, AssetStatusEnums


logger = logging.getLogger(__name__)


class PipelineService(BaseService):

    def __init__(
        self,
        project_model,
        asset_model,
        chunk_model,
        asset_processing_service,
        nlp_service,
    ):
        super().__init__()

        self.project_model = project_model
        self.asset_model = asset_model
        self.chunk_model = chunk_model
        self.asset_processing_service = asset_processing_service
        self.nlp_service = nlp_service

    # ==========================================
    # Cleanup failed indexing run
    # ==========================================
    async def cleanup_failed_run(
        self,
        project_id: ObjectId,
        asset_id: ObjectId,
        run_id: str,
        delete_vectors: bool = False,
    ):
        """
        Cleanup data belonging to the failed run only.
        The previous active run must remain untouched.
        """

        if delete_vectors:
            try:
                await self.nlp_service.delete_run_vectors(
                    project_id=project_id,
                    asset_id=asset_id,
                    run_id=run_id,
                )
            except Exception:
                logger.exception(
                    "Failed to delete vectors for run %s", run_id
                )

        try:
            await self.chunk_model.delete_chunks(
                project_id=project_id,
                asset_id=asset_id,
                run_id=run_id,
            )
        except Exception:
            logger.exception(
                "Failed to delete chunks for run %s", run_id
            )

        try:
            await self.asset_model.release_asset(
                asset_project_id=project_id,
                asset_id=asset_id,
                run_id=run_id,
            )
        except Exception:
            logger.exception(
                "Failed to release asset for run %s", run_id
            )

    # ==========================================
    # Main workflow
    # ==========================================
    async def index_project(
        self,
        project_id: ObjectId,
        owner_id: ObjectId,
        asset_id: Optional[ObjectId] = None,
        do_reset: bool = False,
    ):

        # 1. Validate project ownership
        project = await self.project_model.get_project(
            project_id=project_id,
            owner_id=owner_id,
        )

        if not project:
            raise ValueError("Project not found")

        # 2. Get target assets
        if asset_id is not None:

            asset = await self.asset_model.get_asset_record(
                asset_project_id=project.id,
                asset_id=asset_id,
            )

            if not asset:
                raise ValueError("Asset Not Found")

            assets = [asset]

        else:
            assets = await self.asset_model.get_all_project_assets(
                asset_project_id=project.id,
            )

            if not assets:
                return []

        # 3. Process each asset independently
        results = []

        for asset in assets:

            # Generate a unique run ID
            run_id = str(uuid.uuid4())

            # 4. Claim asset
            claimed_asset = await self.asset_model.claim_asset(
                asset_project_id=project.id,
                asset_id=asset.id,
                run_id=run_id,
                do_reset=do_reset,
            )

            if not claimed_asset:
                continue

            # Preserve previous active run
            old_run_id = claimed_asset.active_run_id

            # ==========================================
            # 5. Extract and chunk
            # ==========================================
            try:
                signal, chunks = (
                    await self.asset_processing_service.process_asset(
                        project=project,
                        asset=claimed_asset,
                        run_id=run_id,
                    )
                )

            except Exception:
                await self.cleanup_failed_run(
                    project_id=project.id,
                    asset_id=claimed_asset.id,
                    run_id=run_id,
                )
                raise

            if signal != ResponseSignal.SUCCESS.value or not chunks:

                await self.asset_model.release_asset(
                    asset_project_id=project.id,
                    asset_id=claimed_asset.id,
                    run_id=run_id,
                )

                continue

            # ==========================================
            # 6. Store chunks in MongoDB
            # ==========================================
            try:
                inserted_count = await self.chunk_model.insert_many_chunks(
                    chunks=chunks,
                )

            except Exception:
                await self.cleanup_failed_run(
                    project_id=project.id,
                    asset_id=claimed_asset.id,
                    run_id=run_id,
                )
                raise

            # ==========================================
            # 7. Embed and insert into Qdrant
            # ==========================================
            try:
                indexed_count = await self.nlp_service.index_into_vector_db(
                    project=project,
                    asset_id=claimed_asset.id,
                    run_id=run_id,
                )

            except Exception:
                await self.cleanup_failed_run(
                    project_id=project.id,
                    asset_id=claimed_asset.id,
                    run_id=run_id,
                    delete_vectors=True,
                )
                raise

            # ==========================================
            # 8. Activate new run
            # ==========================================
            try:
                activated = await self.asset_model.activate_asset_run(
                    asset_project_id=project.id,
                    asset_id=claimed_asset.id,
                    run_id=run_id,
                )

                if not activated:
                    raise RuntimeError(
                        "Failed to activate indexing run"
                    )

            except Exception:
                await self.cleanup_failed_run(
                    project_id=project.id,
                    asset_id=claimed_asset.id,
                    run_id=run_id,
                    delete_vectors=True,
                )
                raise

            # ==========================================
            # 9. Cleanup previous active run
            # ==========================================
            if old_run_id:

                try:
                    await self.nlp_service.delete_run_vectors(
                        project_id=project.id,
                        asset_id=claimed_asset.id,
                        run_id=old_run_id,
                    )

                    await self.chunk_model.delete_chunks(
                        project_id=project.id,
                        asset_id=claimed_asset.id,
                        run_id=old_run_id,
                    )

                except Exception:
                    logger.exception(
                        "Failed to cleanup old run %s for asset %s",
                        old_run_id,
                        claimed_asset.id,
                    )

            # ==========================================
            # 10. Record result
            # ==========================================
            results.append({
                "asset_id": str(claimed_asset.id),
                "run_id": run_id,
                "inserted_chunks": inserted_count,
                "indexed_vectors": indexed_count,
                "old_run_id": old_run_id,
                "status": "indexed",
            })

        return results 
 



             
             
             
         
 