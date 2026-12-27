from bson import ObjectId
from pymongo import InsertOne
from typing import Optional    
from .BaseDataModel import BaseDataModel
from .mongo_db_schemas import DataChunk
from .Enums import DbEnums
from typing import List
from bson import ObjectId
from bson.errors import InvalidId

# the code responsible for dealing with chunks collection in mongodb
class DataChunkModel(BaseDataModel):

    def __init__(self, db_client: object):
        super().__init__(db_client=db_client)
        self.collection = self.db_client[DbEnums.COLLECTION_CHUNK_NAME.value]
        # the chunks collection

    @classmethod
    async def create_instance(cls, db_client: object):
        instance = cls(db_client)
        await instance.init_collection()
        return instance

    async def init_collection(self):
        for index in DataChunk.get_indexes():
            await self.collection.create_index(
                index["key"],
                name=index["name"],
                unique=index["unique"],
            )

    async def insert_data_chunk(self, data_chunk: DataChunk):
        result = await self.collection.insert_one(
            data_chunk.model_dump(
                by_alias=True,
                exclude_none=True
            )
        )
        data_chunk.id = result.inserted_id
        return data_chunk

    async def insert_many_chunks(self, chunks: list, batch_size: int = 100):
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]

            operations = [
                InsertOne(
                    chunk.model_dump(
                        by_alias=True,
                        exclude_none=True
                    )
                )
                for chunk in batch
            ]

            await self.collection.bulk_write(operations)

        return len(chunks)


    async def delete_chunks(self, project_id: ObjectId, asset_id: Optional[ObjectId] = None, version_id: Optional[str] = None):
    
     filter_query = {"chunk_project_id": project_id}
       
     if asset_id is not None:
        filter_query["chunk_asset_id"] = asset_id

     if version_id is not None:
           filter_query["chunk_version_id" ] = version_id 

     result = await self.collection.delete_many(filter_query)

     return result.deleted_count   
 

    # this will be used in the nlp endpoint responsible for putting the chunks(indexing)   
    # into the vector db

    async def get_project_chunks(self,project_id: ObjectId,asset_id: Optional[ObjectId] = None,
                                 batch_size: int = 50,):
       
     if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero")
     
     #build the query to filter by project id and if thers an asset id provided
     query = {"chunk_project_id": project_id}
     if asset_id is not None:
        query["chunk_asset_id"] = asset_id


     #build pagination
     page_no = 1

     while True:
        records = await (
            self.collection.find(query)
            .sort("_id", 1)
            .skip((page_no - 1) * batch_size)
            .limit(batch_size)
            .to_list(length=None)
        )

        if not records:
            break        # if there isnt any chunks stop the loop 

        # this returns the current batch of chunks , and when the function in nlp service
        # needs another batch  this function starts from where it stopped (takes the next 50 chunks)
        yield [DataChunk(**record) for record in records]

        page_no += 1  

    # 3shan fy qdrant e7na bnrg3 el document feh el chuk id 
    # w mn el chunk id da e7na hngeeb b2a el chunk text el asly mn mongodb
    """
    async def get_chunks_by_ids(self, chunk_ids: List[str], project_id: str) -> List[DataChunk]:
      

     # 1. Convert project_id to ObjectId (invalid = caller bug)
     try:
        project_object_id = ObjectId(project_id)
     except (InvalidId, TypeError) as e:
        raise ValueError(f"Invalid project_id: {project_id}") from e

     # 2. Convert chunk ids to ObjectId (skip corrupted ones)
     object_ids = []
     for chunk_id in chunk_ids:
        try:
            object_ids.append(ObjectId(chunk_id))
        except (InvalidId, TypeError):
            self.logger.warning(f"Skipping invalid chunk id: {chunk_id}")

     # 3. Nothing valid to fetch
     if not object_ids:
        return []

     # 4. One query: ids IN list AND belongs to this project
     query = {
        "_id": {"$in": object_ids},
        "chunk_project_id": project_object_id}
     

     records = await self.collection.find(query).to_list(length=None)

     # 5. Convert to DataChunk (no sorting here)
     return [DataChunk(**record) for record in records] 
     """

#     async def get_project_chunks(
#     self,
#     project_id: ObjectId,
#     asset_id: ObjectId,
#     version_id: str,
#     batch_size: int = 50,
# ):
#     if batch_size <= 0:
#         raise ValueError("batch_size must be greater than zero")

#     query = {
#         "chunk_project_id": project_id,
#         "chunk_asset_id": asset_id,
#         "chunk_version_id": version_id,
#     }

#     last_id = None

#     while True:
#         batch_query = query.copy()

#         if last_id is not None:
#             batch_query["_id"] = {"$gt": last_id}

#         records = await (
#             self.collection.find(batch_query)
#             .sort("_id", 1)
#             .limit(batch_size)
#             .to_list(length=batch_size)
#         )

#         if not records:
#             break

#         last_id = records[-1]["_id"]

#         yield [DataChunk(**record) for record in records]

     

 
      
    
 
     
 
     

     
 
 