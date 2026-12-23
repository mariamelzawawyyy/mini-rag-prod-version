
import uuid
import logging
from typing import Optional

from bson import ObjectId

from .BaseService import BaseService
from ..models.Enums import (
    ResponseSignal,
    AssetStatusEnums,
    AssetTypeEnums,
)


logger = logging.getLogger(__name__)

class PipeineService(BaseService):
    def __init__(self,project_model,asset_model,chunk_model,asset_processing_service,nlp_service):
        super().__init__()

        self.project_model = project_model
        self.asset_model = asset_model
        self.chunk_model = chunk_model
        self.asset_processing_service = asset_processing_service
        self.nlp_service =  nlp_service  
        
    async def index_flow (self,project_id = ObjectId , owner_id = ObjectId,asset_id : Optional[str] = None ,
                         do_reset : bool = False):  
        # 1. Validate project ownership
        project = await self.project_model.get_project(
            project_id = project_id ,
            owner_id = owner_id)

        if not project:
            logger.error("Project not found") 
            return ResponseSignal.PROJECT_NOT_FOUND.value  , None 
        
       # 2. Get one asset or all project assets
        if asset_id :
            asset = await self.asset_model.get_asset_record(
                asset_project_id = project.id ,
                file_id = asset_id
            )

            if not asset :
                logger.error("Asset Not Found")  
                return ResponseSignal.NO_ASSETS_FOUND.value , None

            assets = [asset]

        else:
                 
                

         
 
     # 3. Process each asset independently

        # 4. Determine operation
        #    - Resume staged version
        #    - OR generate new version
        #    - Reset always generates new version

        # 5. Claim asset
        #    - If claim fails, skip this asset

        # 6. New indexing only:
        #    - Extract and chunk
        #    - Save chunks in MongoDB
        #    - Set staged_version_id
        #    - Set status = PROCESSED

        # 7. Set status = INDEXING

        # 8. Index chunks into Qdrant

        # 9. If indexing fails:
        #    - Preserve staged chunks
        #    - Release asset
        #    - Set status = PROCESSED

        # 10. If indexing succeeds:
        #     - Activate new version
        #     - Release lock atomically
        #     - Set status = INDEXED

        # 11. Cleanup old version
        #     - Qdrant first
        #     - MongoDB second

     # 12. Return individual results for all assets  


           

      
           



           
 
 
 



             
             
             
         
 