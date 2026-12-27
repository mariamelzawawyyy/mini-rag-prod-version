
import logging
import uuid
from typing import Optional, List
from bson import ObjectId

from .BaseService import BaseService
from ..models.Enums import (
    ResponseSignal,
    AssetTypeEnums,
    AssetStatusEnums,)
 

logger = logging.getLogger(__name__)


class PipelineService(BaseService):
    

    async def index_flow(
        self,
        project_id: str,
        owner_id: str,
        asset_ids: Optional[List[str]] = None,
        do_reset: bool = False,
    ):

        # 1. Validate project ownership

        project = await self.project_model.get_project(
            project_id=project_id,
            owner_id=owner_id,
        )

        if not project:
            logger.warning(
                "Project not found. project_id=%s, owner_id=%s",
                project_id,
                owner_id,
            )
            return ResponseSignal.PROJECT_NOT_FOUND.value, None

        # 2. Get requested assets

        if asset_ids is not None:

            if not asset_ids:
                logger.warning(
                    "Empty asset_ids list. project_id=%s",
                    project_id,
                )
                return ResponseSignal.NO_ASSETS_FOUND.value, None

            assets = await self.asset_model.get_assets_by_ids(
                asset_project_id=project.id,
                asset_ids=asset_ids,
            )

            if len(assets) != len(set(asset_ids)):
                logger.warning(
                    "Some requested assets were not found. project_id=%s",
                    project_id,
                )
                return ResponseSignal.NO_ASSETS_FOUND.value, None

        else:
            result = await self.asset_model.get_all_project_assets(
                asset_project_id=project.id,
                asset_type=AssetTypeEnums.FILE.value,
                page_no=1,
                page_size=50,
            )

            assets = result["items"]

            if not assets:
                logger.warning(
                    "No assets found for project. project_id=%s",
                    project_id,
                )
                return ResponseSignal.NO_ASSETS_FOUND.value, None

        # 3. Process each asset independently

        asset_results = []

        for asset in assets:

            # 4. Determine operation
            #    - Resume staged version
            #    - OR generate new version
            #    - Reset always generates new version

            if do_reset:
                resume = False
                version_id = str(uuid.uuid4())

            elif asset.staged_version_id:
                resume = True
                version_id = asset.staged_version_id

            else:
                resume = False
                version_id = str(uuid.uuid4())

            # Keep the previous versions for later cleanup.

            old_active_version_id = asset.active_version_id
            old_staged_version_id = asset.staged_version_id

            # 5. Claim asset
            #    - If claim fails, skip this asset

            claimed_asset = await self.asset_model.claim_asset(
                asset_project_id=project.id,
                asset_id=asset.id,
                version_id=version_id,
                do_reset=do_reset,
                resume=resume,
            )

            if not claimed_asset:
                logger.warning(
                    "Failed to claim asset. Skipping. asset_id=%s",
                    asset.id,
                )

                asset_results.append({
                    "asset_id": str(asset.id),
                    "status": "skipped",
                    "message": (
                        "Asset is locked or its state does not "
                        "allow this operation."
                    ),
                })

                continue

            # Determine the status to restore if new processing fails.

            fallback_status = (
                AssetStatusEnums.PROCESSED
                if claimed_asset.staged_version_id
                else (
                    AssetStatusEnums.INDEXED
                    if claimed_asset.active_version_id
                    else AssetStatusEnums.FAILED
                )
            )

            # 6. New indexing only:
            #    - Extract and chunk
            #    - Save chunks in MongoDB
            #    - Set staged_version_id
            #    - Set status = PROCESSED

            if not resume:

                # 6.1 Extract and chunk

                try:
                    processing_signal, chunks = (
                        await self.asset_processing_service.process_asset(
                            project=project,
                            asset=claimed_asset,
                            version_id=version_id,
                        )
                    )

                except Exception:
                    logger.exception(
                        "Asset processing failed. asset_id=%s",
                        asset.id,
                    )

                    await self.asset_model.release_asset(
                        asset_project_id=project.id,
                        asset_id=asset.id,
                        version_id=version_id,
                        status=fallback_status,
                    )

                    asset_results.append({
                        "asset_id": str(asset.id),
                        "status": "failed",
                        "message": "Asset processing failed.",
                    })

                    continue

                if processing_signal != ResponseSignal.PROCESSING_SUCCESS.value:

                    logger.error(
                        "Asset processing failed. asset_id=%s",
                        asset.id,
                    )

                    await self.asset_model.release_asset(
                        asset_project_id=project.id,
                        asset_id=asset.id,
                        version_id=version_id,
                        status=fallback_status,
                    )

                    asset_results.append({
                        "asset_id": str(asset.id),
                        "status": "failed",
                        "message": processing_signal,
                    })

                    continue

                # 6.2 Save chunks in MongoDB

                try:
                    inserted_count = (
                        await self.data_chunk_model.insert_many_chunks(
                            chunks=chunks,
                            batch_size=100,
                        )
                    )

                except Exception:
                    logger.exception(
                        "Failed to insert chunks into MongoDB. "
                        "asset_id=%s",
                        asset.id,
                    )

                    await self.data_chunk_model.delete_chunks(
                        project_id=project.id,
                        asset_id=asset.id,
                        version_id=version_id,
                    )

                    await self.asset_model.release_asset(
                        asset_project_id=project.id,
                        asset_id=asset.id,
                        version_id=version_id,
                        status=fallback_status,
                    )

                    asset_results.append({
                        "asset_id": str(asset.id),
                        "status": "failed",
                        "message": "Failed to save chunks in MongoDB.",
                    })

                    continue

                if inserted_count != len(chunks):

                    logger.error(
                        "Not all chunks were inserted. asset_id=%s",
                        asset.id,
                    )

                    await self.data_chunk_model.delete_chunks(
                        project_id=project.id,
                        asset_id=asset.id,
                        version_id=version_id,
                    )

                    await self.asset_model.release_asset(
                        asset_project_id=project.id,
                        asset_id=asset.id,
                        version_id=version_id,
                        status=fallback_status,
                    )

                    asset_results.append({
                        "asset_id": str(asset.id),
                        "status": "failed",
                        "message": "Failed to save all chunks.",
                    })

                    continue

                # 6.3 Set staged_version_id and status = PROCESSED

                completed = await self.asset_model.complete_processing(
                    asset_project_id=project.id,
                    asset_id=asset.id,
                    version_id=version_id,
                )

                if not completed:

                    logger.error(
                        "Failed to complete asset processing. "
                        "asset_id=%s",
                        asset.id,
                    )

                    await self.data_chunk_model.delete_chunks(
                        project_id=project.id,
                        asset_id=asset.id,
                        version_id=version_id,
                    )

                    await self.asset_model.release_asset(
                        asset_project_id=project.id,
                        asset_id=asset.id,
                        version_id=version_id,
                        status=fallback_status,
                    )

                    asset_results.append({
                        "asset_id": str(asset.id),
                        "status": "failed",
                        "message": "Failed to register staged version.",
                    })

                    continue

                # 6.4 Cleanup replaced staged version (Reset only)
                #    - Delete old vectors first
                #    - Delete old MongoDB chunks only if vector deletion succeeds

                if (
                    do_reset
                    and old_staged_version_id
                    and old_staged_version_id != version_id
                ):

                    try:
                        deleted = (
                            await self.nlp_service.delete_version_vectors(
                                project_id=project.id,
                                asset_id=asset.id,
                                version_id=old_staged_version_id,
                            )
                        )

                        if deleted:
                            await self.data_chunk_model.delete_chunks(
                                project_id=project.id,
                                asset_id=asset.id,
                                version_id=old_staged_version_id,
                            )
                        else:
                            logger.error(
                                "Failed to cleanup old staged vectors. "
                                "asset_id=%s, version_id=%s",
                                asset.id,
                                old_staged_version_id,
                            )

                    except Exception:
                        logger.exception(
                            "Old staged version cleanup failed. "
                            "asset_id=%s, version_id=%s",
                            asset.id,
                            old_staged_version_id,
                        )

            # 7. Set status = INDEXING

            status_updated = await self.asset_model.update_asset_status(
                asset_project_id=project.id,
                asset_id=asset.id,
                version_id=version_id,
                new_status=AssetStatusEnums.INDEXING,
            )

            if not status_updated:

                logger.error(
                    "Failed to update asset status to INDEXING. "
                    "asset_id=%s",
                    asset.id,
                )

                asset_results.append({
                    "asset_id": str(asset.id),
                    "status": "failed",
                    "message": "Failed to update asset status.",
                })

                continue

            # 8. Index chunks into Qdrant

            try:
                indexed_count = (
                    await self.nlp_service.index_into_vector_db(
                        project=project,
                        asset_id=asset.id,
                        version_id=version_id,
                    )
                )

            except Exception:
                logger.exception(
                    "Vector indexing failed. asset_id=%s, version_id=%s",
                    asset.id,
                    version_id,
                )

                await self.asset_model.release_asset(
                    asset_project_id=project.id,
                    asset_id=asset.id,
                    version_id=version_id,
                    status=AssetStatusEnums.PROCESSED,
                )

                asset_results.append({
                    "asset_id": str(asset.id),
                    "status": "failed",
                    "message": "Vector indexing failed.",
                })

                continue

            # 9. Activate asset version

            activated = await self.asset_model.activate_asset_version(
                asset_project_id=project.id,
                asset_id=asset.id,
                version_id=version_id,
            )

            if not activated:

                logger.error(
                    "Failed to activate asset version. "
                    "asset_id=%s, version_id=%s",
                    asset.id,
                    version_id,
                )

                asset_results.append({
                    "asset_id": str(asset.id),
                    "status": "failed",
                    "message": "Failed to activate asset version.",
                })

                continue

            # 10. Cleanup old active version
            #     - Delete old vectors first
            #     - Delete old MongoDB chunks only if vector deletion succeeds

            if (
                old_active_version_id
                and old_active_version_id != version_id
            ):

                try:
                    deleted = await self.nlp_service.delete_version_vectors(
                        project_id=project.id,
                        asset_id=asset.id,
                        version_id=old_active_version_id,
                    )

                    if deleted:
                        await self.data_chunk_model.delete_chunks(
                            project_id=project.id,
                            asset_id=asset.id,
                            version_id=old_active_version_id,
                        )
                    else:
                        logger.error(
                            "Failed to cleanup old active vectors. "
                            "asset_id=%s, version_id=%s",
                            asset.id,
                            old_active_version_id,
                        )

                except Exception:
                    logger.exception(
                        "Old active version cleanup failed. "
                        "asset_id=%s, version_id=%s",
                        asset.id,
                        old_active_version_id,
                    )

            # 11. Record successful indexing

            asset_results.append({
                "asset_id": str(asset.id),
                "status": "indexed",
                "version_id": version_id,
                "indexed_count": indexed_count,
            })

        # 12. Return pipeline results

        if any(
            result["status"] != "indexed"
            for result in asset_results
        ):
            return ResponseSignal.INSERT_INTO_VECTORDB_ERROR.value, asset_results

        return ResponseSignal.INSERT_INTO_VECTORDB_SUCCESS.value, asset_results
 


           

      
           



           
 
 
 



             
             
             
         
 