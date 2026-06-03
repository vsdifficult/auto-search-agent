from pydantic import BaseModel 

class QueryDto(BaseModel): 
    topic: str 
    subtopic: str 
    num_results: str 
    