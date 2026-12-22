from typing import Optional
from bson import ObjectId
from pymongo import ReturnDocument

from .BaseDataModel import BaseDataModel
from .mongo_db_schemas import Asset
from .Enums import DbEnums, AssetStatusEnums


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
    ):
        if isinstance(asset_project_id, str):
            asset_project_id = ObjectId(asset_project_id)

        query = {"asset_project_id": asset_project_id}
        if asset_type:
            query["asset_type"] = asset_type

        records = await self.collection.find(query).to_list(length=None)
        return [Asset(**record) for record in records]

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


  

     


