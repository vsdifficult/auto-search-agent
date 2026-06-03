from typing import Optional
from pydantic import BaseModel, Field
from typing_extensions import TypedDict


# ---------- Agent State ----------

class AgentState(TypedDict):
    topic: str
    subtopic: str
    content: list[str]
    collected_data: list[str]


# ---------- Indexed Document ----------

class IndexedDocument(BaseModel):
    id: str
    url: str
    title: str
    text: str
    topic: str
    subtopic: str
    chunk_index: int = 0


# ---------- API DTOs ----------

class IndexRequest(BaseModel):
    url: str
    topic: str = "general"
    subtopic: str = ""
    collection_name: str = "documents"


class SearchRequest(BaseModel):
    query: str
    collection_name: str = "documents"
    limit: int = Field(default=10, ge=1, le=50)
    topic_filter: Optional[str] = None


class CrawlAndIndexRequest(BaseModel):
    query: str                          
    topic: str = "general"
    subtopic: str = ""
    collection_name: str = "documents"
    max_pages: int = Field(default=5, ge=1, le=20)


class SearchResult(BaseModel):
    id: str
    score: float
    url: str
    title: str
    text: str
    topic: str
    subtopic: str
    chunk_index: int


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
    total: int


class IndexResponse(BaseModel):
    success: bool
    url: str
    chunks_indexed: int
    collection_name: str
    message: str = ""


class CollectionInfo(BaseModel):
    name: str
    points_count: int


class StatusResponse(BaseModel):
    status: str
    qdrant_ok: bool
    model_loaded: bool
    collections: list[CollectionInfo]