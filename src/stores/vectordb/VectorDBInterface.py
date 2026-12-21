from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from .VectorDBSchemas import RetrievedPoint
 
class VectorDBInterface(ABC):

    # THESE ARE MANDATORY FUNCTIONS FOR CONNECTING AND DISCONNECTING THE DB
    @abstractmethod
    def connect(self) -> None:
        pass

    @abstractmethod
    def disconnect(self) -> None:
        pass

    ################ SHARED COLLECTION OPEARTIONS ############  

    # the architecture will follow that we will create a single shared collection
    # that will store all vectors created from chunks from DIFERENT AND ALL PROJECTS
    # we will differ them by using project id (mongo) and maybe asset id or owner id

    # create the shared collection for the first time ever 
    # wont need to create it later 
    @abstractmethod
    def create_collection(self,collection_name: str,embedding_size: int) -> bool:
        pass 

    # check if the shared collection exists , if it doesnt we will use the 
    # create_collection function ( this is in the first time ever)
    @abstractmethod
    def does_collection_exist(self, collection_name: str) -> bool:
        pass

    @abstractmethod
    def get_collection_info(self, collection_name: str) -> Any:
        pass

    # we wont use it in our normal rag workflow , but we might need it later if we want to 
    # create another collection that supports another dimension
    # because in qdrant the collection only supports one embedding dimension we cant change it
    @abstractmethod
    def delete_collection(self, collection_name: str) -> bool:
        pass

    ############# POINTS OPERATIONS ##############

    # the data stored inside the collection is called point
    # in our case the point is the vector
 
    # nfs insert one bs bdl ma adeeh haga wahd ahdeeh list 3shan homa kaza haga
    # w 3shan law el user b3t kteeer m7tosh kolgohom mara wa7da h3mlhom insert 3la batches
    # y3ny 50 kol mara w kda y3ny
    @abstractmethod
    def insert_points(self,collection_name: str,vectors: List[List[float]],
                      metadata: List[Dict[str, Any]],
                      batch_size: int = 50) -> bool:  
        pass
    
    # dlw2ty el search by vector lazem yekon byakhod project id as a mandatory paramter
    # w asset id yb2a optional
    # el sbb enna hn3ml el filtering hena msh nlp service maslan en el function dy lazm tb2a mawgooda
    # fy ay provider ay had hy3mlo w lazm ykon 3ndo project id ka parameter
    @abstractmethod
    def search_by_vector(self,collection_name: str,vector: List[float],project_id: str,limit: int = 10,
                         asset_ids: Optional[List[str]] = None) -> List[RetrievedPoint]:
     
        """
        Search the collection, always scoped to project_id.
         asset_ids:
            None  -> search the whole project.
            []    -> return no results (NOT "all assets").
            [...] -> search only within these assets.
        Returns an empty list when there are no results (never None).
        """
        pass

    # when writing interface methods try to be mofasala as possible
    # y3ny mktbsh search bas 3shan momkn b3d keda a7ot function tanya
    # esmha search by vector and index msln
    # -> in interface a7awel afasal elfunction 3la 2ad m2dr <-
 
      
    @abstractmethod
    def delete_points(self,collection_name: str,project_id: str,asset_id: Optional[str] = None) -> bool:
        pass
         
         
         
         
     
         
 
     
     
     
 
     

    
       