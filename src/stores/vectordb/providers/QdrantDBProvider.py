import logging
import uuid
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient, models
from ..VectorDBInterface import VectorDBInterface
from ..VectorDBEnums import DistanceMethodEnums
from ..VectorDBSchemas import RetrievedPoint 
 
 
class QdrantDB(VectorDBInterface):
    def __init__(self, db_path: str, distance_method: str):

        self.client = None
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)

        if distance_method == DistanceMethodEnums.COSINE.value:
            self.distance_method = models.Distance.COSINE
        elif distance_method == DistanceMethodEnums.DOT.value:
            self.distance_method = models.Distance.DOT
         
    ######################### CONNECTION MANAGEMENT ######################### 
    # HERE WE CREATE THE LOCAL STORAGE CLIENT 
    def connect(self) -> None:
        self.client = QdrantClient(path=self.db_path)

    def disconnect(self) -> None:
        if self.client:
            self.client.close()
        self.client = None


    ######################### COLLECTION MANAGEMENT ######################### 
    def does_collection_exist(self, collection_name: str) -> bool:
        return self.client.collection_exists(collection_name=collection_name)
  
    def get_collection_info(self, collection_name: str) -> Any:
        return self.client.get_collection(collection_name=collection_name)

    def delete_collection(self, collection_name: str) -> bool:
        # validation first
        if self.does_collection_exist(collection_name):
            return self.client.delete_collection(collection_name=collection_name)
        return False

    def create_collection(self,collection_name: str,embedding_size: int) -> bool:

     # law mawgood msh h3mlo tany  
     if self.does_collection_exist(collection_name):
        return False
     
     # law msh mawgood h3mlo create w dy ghalban awl maara hst3ml feha el app 
     self.client.create_collection(
        collection_name=collection_name,
        vectors_config=models.VectorParams(
            size=embedding_size,
            distance=self.distance_method,
        ),)
     return True  

      

        
    ######################### POINTS MANAGEMENT #########################
    def insert_points(self,collection_name: str,vectors: List[List[float]]
                      ,metadata: List[Dict[str, Any]],
                      point_ids:List[str],
                      batch_size: int = 50) -> bool: 
  
     # Check if the collection exists.
     if not self.does_collection_exist(collection_name):
        self.logger.error(
            f"Cannot insert into non-existent collection: {collection_name}")
        return False

     # Validate batch size.
     if batch_size <= 0:
        self.logger.error("batch_size must be greater than zero")
        return False

     
     # Ensure that each vector has corresponding metadata and point ID.
     if not (len(vectors) == len(metadata) == len(point_ids)):
      self.logger.error(
            "The number of vectors, metadata records, and point IDs must match"
        )
      return False 

      

     # load the points batch by batch upload 50 each time 
     for i in range(0, len(vectors), batch_size):
        end = i + batch_size

       # Build Qdrant points for the current batch.
        batch_points = []

        for j in range(i, min(end, len(vectors))):
            point = models.PointStruct(
                id=point_ids[j],
                vector=vectors[j],
                payload=metadata[j],
            )

            batch_points.append(point)

        # Upload the current batch to Qdrant.
        try:
            self.client.upload_points(
                collection_name=collection_name,
                points=batch_points,
            )
        except Exception as e:
            self.logger.error(f"Error while inserting batch: {e}")
            return False

     return True

    
    def search_by_vector(self,collection_name: str,vector: List[float],project_id: str,limit: int = 10,
                             asset_ids: Optional[List[str]] = None) -> List[RetrievedPoint]:

     # Step 1: Check if the collection exists.
     if not self.does_collection_exist(collection_name):
        self.logger.error(
            f"Cannot search in non-existent collection: {collection_name}"
        )
        return [] 

     # Step 2 : Build the mandatory project filter
     filter_conditions = [
        models.FieldCondition(
            key="project_id",
            match=models.MatchValue(value=project_id),)]

     # Step 3: Add asset filter if asset_ids were provided.
     if asset_ids is not None:

        # Return no results if the provided asset_ids list is empty.
        if not asset_ids:
            return []

        filter_conditions.append(
            models.FieldCondition(
                key="asset_id",
                match=models.MatchAny(any=asset_ids),))

     # Step 4: Build the Qdrant filter.
     search_filter = models.Filter(must=filter_conditions)

     # Step 5: Search for the most similar vectors.
     try:
        search_results = self.client.query_points(
            collection_name=collection_name,
            query=vector,
            query_filter=search_filter,
            limit=limit,
            with_payload=True,
            with_vectors=False,
        ).points

     except Exception as e:
        self.logger.error(f"Error while searching Qdrant: {e}")
        return []

     # Step 6: Convert Qdrant results into RetrievedPoint objects.
     retrieved_points = [
        RetrievedPoint(
            chunk_id=point.payload["chunk_id"],
            asset_id=point.payload["asset_id"],
            score=point.score,
        )
        for point in search_results]
     

     # Step 7: Return the retrieved points.
     return retrieved_points



    
def delete_points(self,collection_name: str,project_id: str,asset_id: Optional[str] = None,) -> bool:
   
    # Step 1: Check if the collection exists.
    if not self.does_collection_exist(collection_name):
        self.logger.error(
            f"Cannot delete points in non-existent collection: {collection_name}"
        )
        return False

    # Step 2: Build the mandatory project filter.
    filter_conditions = [
        models.FieldCondition(
            key="project_id",
            match=models.MatchValue(value=project_id),
        )
    ]

    # Step 3: Add asset filter if asset_id was provided.
    if asset_id is not None:
        filter_conditions.append(
            models.FieldCondition(
                key="asset_id",
                match=models.MatchValue(value=asset_id),
            )
        )

    # Step 4: Build the delete filter.
    delete_filter = models.Filter(
        must=filter_conditions
    )

    # Step 5: Delete the matching points from Qdrant.
    try:
        self.client.delete(
            collection_name=collection_name,
            points_selector=models.FilterSelector(
                filter=delete_filter
            ),
            wait=True,
        )

    except Exception as e:
        self.logger.error(f"Error while deleting points: {e}")
        return False

    # Step 6: Return True after successful deletion.
    return True

     
     
     
     
 
 
 


       
         
     
             
          
         
     
   
 
   

           



