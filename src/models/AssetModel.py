from typing import Optional
from bson import ObjectId
from .BaseDataModel import BaseDataModel
from .mongo_db_schemas import Asset
from .Enums import DbEnums , AssetStatusEnums 
from pymongo import ReturnDocument
 
 
  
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
        file_id : str  
    ):
        record = await self.collection.find_one(
            {
                "asset_project_id": asset_project_id,
                "asset_name" : file_id 
            }
        )
        return Asset(**record) if record else None 


    # Versioned Indexing management 
    # in th pipeline service every change that will happen during the indexing process will affect the
    # asset document in mongodb
 
    async def claim_asset(self,asset_project_id: ObjectId,asset_id: ObjectId,run_id: str,allowed_statuses: list[str],):
     
     result = await self.collection.find_one_and_update(
        # first: find the asset that has these data [the filter]
        {
            "_id": asset_id,
            "asset_project_id": asset_project_id,
            "processing_run_id": None,
            "asset_status": {"$in": allowed_statuses},
        },
        # if the filter is met, we will update these following fields in the asset
        {
            "$set": {
                "processing_run_id": run_id,
                "pending_run_id": run_id,
                "asset_status": AssetStatusEnums.PROCESSING.value,
            }
        },
        return_document=ReturnDocument.AFTER,
    )

     return Asset(**result) if result else None


    async def update_asset_status(self,asset_project_id: ObjectId,asset_id: ObjectId,run_id: str,new_status:AssetStatusEnums):
        result = await self.collection.update_one(
            {
                "_id": asset_id,
               "asset_project_id": asset_project_id, 
               "processing_run_id": run_id 
            } ,
            {
                "$set" : {
                    "asset_status" :new_status.value
                }

            }
        ) 
        return result.modified_count > 0

    async def activate_asset_run(self,asset_project_id: ObjectId,asset_id: ObjectId,run_id: str,):
     result = await self.collection.update_one(
        {
            "_id": asset_id,
            "asset_project_id": asset_project_id,
            "processing_run_id": run_id,
            "pending_run_id": run_id,
        },
        {
            "$set": {
                "active_run_id": run_id,
                "pending_run_id": None,
                "processing_run_id": None,
                "asset_status": AssetStatusEnums.INDEXED.value,
            }
        },
    )

     return result.modified_count > 0 

    async def release_asset(self,asset_project_id: ObjectId,asset_id: ObjectId,run_id: str,):
     result = await self.collection.update_one(
         {
            "_id": asset_id,
            "asset_project_id": asset_project_id,
            "processing_run_id": run_id,
        },
        {
            "$set": {
                "processing_run_id": None,
                "pending_run_id": None,
                "asset_status": AssetStatusEnums.FAILED.value,
            }
        },
    )

     return result.modified_count > 0


  

     


