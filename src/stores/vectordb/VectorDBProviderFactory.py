from .providers import QdrantDB
from .VectorDBEnums  import VectorDBEnums
from services.BaseService import BaseService

class VectorDBProviderFactory:
    def __init__(self,config):
        self.config = config
        self.base_service = BaseService()

    def create(self, provider: str):
       if provider == VectorDBEnums.QDRANT.value:
           db_path = self.base_service.get_vectordb_path(
               db_name = self.config.vector_db_path  
           ) 
           return QdrantDB( 
               db_path = db_path ,
               distance_method = self.config.vector_db_distance_method 
           ) 