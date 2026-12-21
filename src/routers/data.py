
import os
import logging

 
from fastapi import APIRouter, Depends, UploadFile, status
from fastapi.responses import JSONResponse

from ..database.mongo import get_mongo_db
from ..dependencies import get_current_user
from ..helpers.config import get_settings, Settings
from ..services import DataService, ProcessService
from ..models.Enums import ResponseSignal, AssetTypeEnums
 
from ..models.mongo_db_schemas import DataChunk, Asset
from ..models.mini_rag_postgres.schemas.User import User
from .schemas.data import ProcessRequest

logger = logging.getLogger("uvicorn.error")

data_router = APIRouter(prefix="/api/v1/data", tags=["api_v1", "data"])



@data_router.post("/upload/{project_id}")
async def upload_data(
    project_id: str,
    file: UploadFile,
    mongo_db=Depends(get_mongo_db),
    current_user: User = Depends(get_current_user),):
 
    owner_id = str(current_user.user_id)
    data_service = await DataService.create_instance(db_client=mongo_db)

    signal, data = await data_service.upload_file(
        file=file,
        project_id=project_id,
        owner_id=owner_id,
    )

  

     

 
 
 
  
 

    
     
     
     
     
 




 




 
 