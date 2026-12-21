from typing import List, Literal, Optional
from pydantic import BaseModel, Field
from routers.schemas.nlp import RetrievedDocument

 
class LLMMessage(BaseModel):
    role: str
    content: str
 


class LLMRequest(BaseModel):
    # dy el data el hatkhosh lel model 3shan y3ml generate answer 
    system_prompt: str  # ely gay mn el template parser
    chat_history: List[LLMMessage] = Field(default_factory=list) # history elabl kda
    user_prompt: str # el el user asln b3to
    documents: List[RetrievedDocument] = Field(default_factory=list) # el docs bta3t mongodb
                                                                  # ely gebnaha b vector search   
    max_output_tokens: Optional[int] = Field(default=None, gt=0)
    temperature: Optional[float] = Field(default=None, ge=0, le=2)


class LLMUsage(BaseModel):
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None


class LLMResponse(BaseModel):
    text: str
    usage: Optional[LLMUsage] = None
    finish_reason: Optional[str] = None 