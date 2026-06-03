from fastapi import APIRouter, HTTPException

from src.models.agent_schemas import (
    SearchRequest,
    SearchResponse,
    IndexRequest,
    IndexResponse,
    CrawlAndIndexRequest,
    StatusResponse,
    CollectionInfo,
)
from src.core.services.embedding_service import embedding_service
from src.core.services.vector_service import vector_service
from src.core.services.index_service import index_url, crawl_and_index

router = APIRouter()


@router.get("/status", response_model=StatusResponse)
async def status():
    qdrant_ok = await vector_service.health_check()
    model_loaded = embedding_service._model is not None
    collections_raw = await vector_service.list_collections()
    return StatusResponse(
        status="ok",
        qdrant_ok=qdrant_ok,
        model_loaded=model_loaded,
        collections=[CollectionInfo(**c) for c in collections_raw],
    )


@router.post("/search", response_model=SearchResponse)
async def search(req: SearchRequest):
    query_emb = await embedding_service.encode_async(req.query)
    results = await vector_service.search(
        collection_name=req.collection_name,
        query_vector=query_emb[0].tolist(),
        limit=req.limit,
        topic_filter=req.topic_filter,
    )
    return SearchResponse(query=req.query, results=results, total=len(results))


@router.post("/index/url", response_model=IndexResponse)
async def index_single_url(req: IndexRequest):
    resp = await index_url(req)
    if not resp.success:
        raise HTTPException(status_code=422, detail=resp.message)
    return resp


@router.post("/index/crawl", response_model=list[IndexResponse])
async def crawl_index(req: CrawlAndIndexRequest):
    results = await crawl_and_index(req)
    if not results:
        raise HTTPException(status_code=422, detail="No pages crawled")
    return results


@router.delete("/collection/{name}")
async def delete_collection(name: str):
    ok = await vector_service.delete_collection(name)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Collection '{name}' not found or error")
    return {"deleted": name}