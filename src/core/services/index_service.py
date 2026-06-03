from uuid import uuid4
from src.models.agent_schemas import (
    IndexedDocument,
    IndexRequest,
    IndexResponse,
    CrawlAndIndexRequest,
)
from src.core.services.embedding_service import embedding_service
from src.core.services.vector_service import vector_service
from src.core.services.crawler_service import crawler_service


async def index_url(req: IndexRequest) -> IndexResponse:
    """Индексирует один URL."""
    docs = await crawler_service.crawl_and_prepare(req.url, req.topic, req.subtopic)
    if not docs:
        return IndexResponse(
            success=False,
            url=req.url,
            chunks_indexed=0,
            collection_name=req.collection_name,
            message="Failed to crawl or extract text from URL",
        )

    return await _embed_and_store(docs, req.collection_name, req.url)


async def crawl_and_index(req: CrawlAndIndexRequest) -> list[IndexResponse]:
    """Ищет страницы по запросу и индексирует их."""
    urls = await crawler_service.search_web(req.query, req.max_pages)
    if not urls:
        return []

    responses = []
    for url in urls:
        single_req = IndexRequest(
            url=url,
            topic=req.topic,
            subtopic=req.subtopic,
            collection_name=req.collection_name,
        )
        resp = await index_url(single_req)
        responses.append(resp)

    return responses


async def _embed_and_store(
    docs: list[IndexedDocument],
    collection_name: str,
    original_url: str,
) -> IndexResponse:
    """Чанкует, эмбедит и сохраняет документы."""
    chunked_docs: list[IndexedDocument] = []

    for doc in docs:
        chunks = embedding_service.chunk_text(doc.text)
        for i, chunk in enumerate(chunks):
            chunked_docs.append(
                IndexedDocument(
                    id=doc.id,
                    url=doc.url,
                    title=doc.title,
                    text=chunk,
                    topic=doc.topic,
                    subtopic=doc.subtopic,
                    chunk_index=i,
                )
            )

    if not chunked_docs:
        return IndexResponse(
            success=False,
            url=original_url,
            chunks_indexed=0,
            collection_name=collection_name,
            message="No chunks produced",
        )

    texts = [d.text for d in chunked_docs]
    embeddings = await embedding_service.encode_async(texts)
    embeddings_list = embeddings.tolist()

    ok = await vector_service.upsert_documents(collection_name, chunked_docs, embeddings_list)

    return IndexResponse(
        success=ok,
        url=original_url,
        chunks_indexed=len(chunked_docs),
        collection_name=collection_name,
        message="OK" if ok else "Qdrant upsert failed",
    )