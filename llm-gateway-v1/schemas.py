from pydantic import BaseModel, Field
from typing import Literal 
 
class UserCreate(BaseModel): # what is base model and why are we passing it as an argument here?
    username:str
    token_limit: int = Field(gt=0) # what is Field and meaning of gt=0, what else gt can take?
    # it let's you attach more validation rules, constraints and metadata to the attribute
    # gt is greater than, lt less than, multiple_of=10

class UserResponse(BaseModel):
    username: str
    token_limit: int

class ExtractRequest(BaseModel):
    username: str
    raw_text: str = Field(min_length =5)

class TicketExtraction(BaseModel):
    category: Literal["bug", "feature", "billing","outage","other"] # what is literal why can't we just use array or list here
    urgency : int = Field(ge=1,le=5)
    action_item : str

class ChatStreamerRequest(BaseModel):
    username: str
    prompt: str = Field(min_length=1)