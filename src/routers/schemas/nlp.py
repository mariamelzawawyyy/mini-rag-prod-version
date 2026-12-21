from pydantic import BaseModel
from typing import Optional , List
 


class RetrievedDocument(BaseModel):
    chunk_id: str
    asset_id: str
    text: str
    score: float

class PushRequest(BaseModel):
    do_reset : Optional[bool] = False 




# this schema is what will the search endpoint recieves when the frontend
# wants to return the most relevant chunks 
# as project ids and asset ids are optional
# where we have three cases
# first the user wants to search based on all the projects he has 
# he wants to search on  a specific project/s only
# he wants to search on specific asset/s ( we need project_ids to check if 
# these assets ids really belong to them)
class SearchRequest(BaseModel):
    text: str
    limit: int = 10
    project_ids: Optional[List[str]] = None
    asset_ids: Optional[List[str]] = None 

