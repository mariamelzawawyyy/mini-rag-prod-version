from abc import ABC, abstractmethod
from typing import List  
from LLMSchemas import LLMRequest , LLMResponse

#these are the mandatory methods for any llm provider ever  
# and also this is a contract in which every function recieves set of variables
# and must return a variable of a certain type   
class LLMInterface(ABC):

    @abstractmethod
    def set_generation_model(self, model_id: str) -> None :
    # sets the provider's generation model , returns nothing   
        pass
     

    @abstractmethod
    def set_embedding_model(self, model_id: str, embedding_size: int) -> None:
    # set the embedding model we will create vectors from 
    # set the embedding size as vector db needs an embedding size to store the vectors in it
    # returns nothing 
        pass
 
    @abstractmethod
    def generate_text(self,request: LLMRequest) -> LLMResponse :
         
    # the only mandatory thing here is the prompt to generate the text 
    # the others have default options in the llm provider
    # returns the  generated text as string    
       pass
         

    @abstractmethod
    def embed_text(self, text: str, document_type: str) -> List[float]:
    # give it the text we want to create embeddings from 
    # and its type whether it is query from user 
    # or search query 
    # returns the embedding vector which is a list of float numbers
        pass

 
    @abstractmethod
    def count_tokens(self, request: LLMRequest) -> int:
       pass
  
        
         


 