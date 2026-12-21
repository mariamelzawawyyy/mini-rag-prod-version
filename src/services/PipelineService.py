from .BaseService import BaseService
from ..models.Enums import ResponseSignal
from bson import ObjectId
from typing import Optional
import uuid
from ..models.Enums import AssetStatusEnums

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
    # Main workflow
    # ==========================================
    async def index_project(
    self,
    project_id: ObjectId,
    owner_id: ObjectId,
    asset_id: Optional[ObjectId] = None,
    do_reset: bool = False,):
 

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
        assets = [asset] if asset else []

    else:
        assets = await self.asset_model.get_all_project_assets(
            asset_project_id=project.id,
        )

    # 3. Process each asset independently
    results = []

    for asset in assets:

        # Generate a unique run ID
        run_id = str(uuid.uuid4())

        # Claim the asset
        allowed_statuses = [
            AssetStatusEnums.UPLOADED.value,
            AssetStatusEnums.PROCESSED.value,
            AssetStatusEnums.FAILED.value,
        ]

        if do_reset:
            allowed_statuses.append(
                AssetStatusEnums.INDEXED.value
            )

        claimed_asset = await self.asset_model.claim_asset(
            asset_project_id=project.id,
            asset_id=asset.id,
            run_id=run_id,
            allowed_statuses=allowed_statuses,
        )

        if not claimed_asset:
            continue

        # Preserve the previous active run
        old_run_id = claimed_asset.active_run_id

        # 4. Extract and chunk the asset
        signal, chunks = await self.asset_processing_service.process_asset(
            project=project,
            asset=claimed_asset,
            run_id=run_id,
        )

        if signal != ResponseSignal.SUCCESS.value:
            continue

        # 5. Store chunks in MongoDB
        inserted_count = await self.chunk_model.insert_many_chunks(
            chunks=chunks,
        )

        # 6. Generate embeddings and insert vectors into Qdrant
        indexed_count = await self.nlp_service.index_into_vector_db(
            project=project,
            asset_id=claimed_asset.id,
            run_id=run_id,
        )

        # 7. Activate the new run
        activated = await self.asset_model.activate_asset_run(
            asset_project_id=project.id,
            asset_id=claimed_asset.id,
            run_id=run_id,
        )

        if not activated:
            raise RuntimeError("Failed to activate indexing run")

        results.append({
            "asset_id": str(claimed_asset.id),
            "run_id": run_id,
            "inserted_chunks": inserted_count,
            "indexed_vectors": indexed_count,
            "old_run_id": old_run_id,
            "status": "indexed",
        })

    return results 


         
      


     
     
                                                           
                                                        
     
     
     
     


    # ==========================================
    # Asset-level workflow
    # ==========================================

    async def _index_single_asset(
        self,
        project,
        asset,
        do_reset: bool,
        chunk_size: int,
        overlap_size: int,
    ):
        """
        Manage the complete indexing lifecycle of one asset.
        """
        pass

    # ==========================================
    # Run management
    # ==========================================

    async def _prepare_new_run(
        self,
        project,
        asset,
        do_reset: bool,
    ):
        """
        Decide whether to start a new run and claim the asset.
        """
        pass

    async def _cleanup_old_run(
        self,
        project_id,
        asset_id,
        old_run_id: str,
    ):
        """
        Delete old chunks and vectors after successful activation.
        """
        pass 
 



             
             
             
         
 