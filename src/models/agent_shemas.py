from typing_extensions import TypedDict
from pydantic import BaseModel 

class AgentState(TypedDict): 
    topic: str 
    subtopic: str
    content: list[str] 
    collected_data: list[str] 

class VectorInsertQuery(BaseModel): 
    topic: str 
    subtopic: str
    vec_content: list[float]
    collection_name: str 
