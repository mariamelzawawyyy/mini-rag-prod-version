from typing import Optional
from bson import ObjectId
from pymongo import ReturnDocument

from .BaseDataModel import BaseDataModel
from .mongo_db_schemas import Asset
from .Enums import DbEnums, AssetStatusEnums
from typing import List
from bson.errors import InvalidId

class AssetModel(BaseDataModel):

    def __init__(self, db_client: object):
        super().__init__(db_client=db_client)
        self.collection = self.db_client[DbEnums.COLLECTION_ASSET_NAME.value]

    @classmethod
    async def create_instance(cls, db_client: object):
        instance = cls(db_client)
        await instance.init_collection()
        return instance

    async def init_collection(self):
        for index in Asset.get_indexes():
            await self.collection.create_index(
                index["key"],
                name=index["name"],
                unique=index["unique"],
            )

    async def create_asset(self, asset: Asset):
        result = await self.collection.insert_one(
            asset.model_dump(by_alias=True, exclude_none=True)
        )
        asset.id = result.inserted_id
        return asset

    async def get_all_project_assets(
    self,
    asset_project_id: ObjectId,
    asset_type: Optional[str] = None,
    page_no: int = 1,
    page_size: int = 50,):
 
     if isinstance(asset_project_id, str):
        asset_project_id = ObjectId(asset_project_id)

     query = {"asset_project_id": asset_project_id}

     if asset_type:
        query["asset_type"] = asset_type

     # Get total number of assets
     total = await self.collection.count_documents(query)

     # Calculate number of pages
     total_pages = total // page_size

     if total % page_size > 0:
        total_pages += 1

     # Fetch assets using pagination
     cursor = self.collection.find(query).sort("_id", -1).skip(
        (page_no - 1) * page_size
     ).limit(page_size)

     assets = []

     async for document in cursor:
        assets.append(
            Asset(**document)
        )
 
     return {
        "items": assets,
        "total": total,
        "page_no": page_no,
        "page_size": page_size,
        "total_pages": total_pages,
     } 

     

    async def get_asset_record(
        self,
        asset_project_id: ObjectId,
        file_id: str,
    ):
        record = await self.collection.find_one(
            {
                "asset_project_id": asset_project_id,
                "asset_name": file_id,
            }
        )
        return Asset(**record) if record else None

 
    async def get_assets_by_ids(
    self,
    asset_project_id: ObjectId,
    asset_ids: List[str],):
     try:
        if isinstance(asset_project_id, str):
            asset_project_id = ObjectId(asset_project_id)

        asset_ids = [
            ObjectId(asset_id) if isinstance(asset_id, str) else asset_id
            for asset_id in asset_ids
        ]

     except InvalidId:
        return []

     # Fetch all requested assets in one query

     query = {
        "_id": {"$in": asset_ids},
        "asset_project_id": asset_project_id,
     }

     records = await self.collection.find(query).to_list(length=None)
 
     return [Asset(**record) for record in records]
    
    

    # ==========================================
    # Versioned indexing management
    # ==========================================

    async def claim_asset(self, asset_project_id: ObjectId,asset_id: ObjectId,version_id: str,do_reset: bool = False, resume: bool = False,):
       
       if resume and do_reset:
               raise ValueError("Cannot resume and reset at the same time.")

       allowed_statuses = [
               AssetStatusEnums.UPLOADED.value,
               AssetStatusEnums.PROCESSED.value,
               AssetStatusEnums.FAILED.value,]
   

       if do_reset:
        allowed_statuses.append(AssetStatusEnums.INDEXED.value)

       query = {
        "_id": asset_id,
        "asset_project_id": asset_project_id,
        "locked_by": None,
        "asset_status": {"$in": allowed_statuses},}
     

       if resume:
        query["staged_version_id"] = version_id

       elif not do_reset:
        query["staged_version_id"] = None

       result = await self.collection.find_one_and_update(
        query,
        {
            "$set": {
                "locked_by": version_id,
                "asset_status": AssetStatusEnums.PROCESSING.value,
            }
        },
        return_document=ReturnDocument.AFTER,)
     

       return Asset(**result) if result else None 

    async def update_asset_status(
        self,
        asset_project_id: ObjectId,
        asset_id: ObjectId,
        version_id: str,
        new_status: AssetStatusEnums,
    ):
        result = await self.collection.update_one(
            {
                "_id": asset_id,
                "asset_project_id": asset_project_id,
                "locked_by": version_id,
            },
            {"$set": {"asset_status": new_status.value}},
        )
        return result.matched_count > 0
 
    async def activate_asset_version(
    self,
    asset_project_id: ObjectId,
    asset_id: ObjectId,
    version_id: str,):
 
     result = await self.collection.update_one(
        {
            "_id": asset_id,
            "asset_project_id": asset_project_id,
            "locked_by": version_id,
            "staged_version_id": version_id,
        },
        {
            "$set": {
                "active_version_id": version_id,
                "staged_version_id": None,
                "locked_by": None,
                "asset_status": AssetStatusEnums.INDEXED.value,
            }
        },
    )

     return result.matched_count > 0

    async def release_asset(
        self,
        asset_project_id: ObjectId,
        asset_id: ObjectId,
        version_id: str,
        status: AssetStatusEnums,
    ):
        result = await self.collection.update_one(
            {
                "_id": asset_id,
                "asset_project_id": asset_project_id,
                "locked_by": version_id,
            },
            {
                "$set": {
                    "locked_by": None,
                    "asset_status": status.value,
                }
            },
        )
        return result.matched_count > 0 


  

     


