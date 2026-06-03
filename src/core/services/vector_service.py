from uuid import uuid4
from typing import Optional

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)

from src.config import settings
from src.models.agent_schemas import IndexedDocument, SearchResult

class VectorService:
    """
    Управляет коллекциями и точками в Qdrant.
    Создаёт коллекцию если не существует, делает upsert чанков, ищет.
    """

    def __init__(self):
        self.client = AsyncQdrantClient(
            host=settings.qdrant_host,
            port=settings.qdrant_port,
        )

    async def health_check(self) -> bool:
        try:
            await self.client.get_collections()
            return True
        except Exception as e:
            print(f"[VectorService] Qdrant health check failed: {e}")
            return False

    async def ensure_collection(self, collection_name: str) -> bool:
        """Создаёт коллекцию если её нет."""
        try:
            existing = await self.client.get_collections()
            names = [c.name for c in existing.collections]
            if collection_name not in names:
                await self.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=VectorParams(
                        size=settings.embedding_dim,
                        distance=Distance.COSINE,
                    ),
                )
                print(f"[VectorService] Created collection: {collection_name}")
            return True
        except Exception as e:
            print(f"[VectorService] ensure_collection error: {e}")
            return False

    async def upsert_documents(
        self,
        collection_name: str,
        documents: list[IndexedDocument],
        embeddings: list[list[float]],
    ) -> bool:
        """Вставляет/обновляет документы с их векторами."""
        assert len(documents) == len(embeddings), "docs and embeddings must match"

        await self.ensure_collection(collection_name)

        points = [
            PointStruct(
                id=str(uuid4()),
                vector=emb,
                payload={
                    "doc_id": doc.id,
                    "url": doc.url,
                    "title": doc.title,
                    "text": doc.text,
                    "topic": doc.topic,
                    "subtopic": doc.subtopic,
                    "chunk_index": doc.chunk_index,
                },
            )
            for doc, emb in zip(documents, embeddings)
        ]

        try:
            await self.client.upsert(collection_name=collection_name, points=points)
            return True
        except Exception as e:
            print(f"[VectorService] upsert error: {e}")
            return False

    async def search(
        self,
        collection_name: str,
        query_vector: list[float],
        limit: int = 10,
        topic_filter: Optional[str] = None,
    ) -> list[SearchResult]:
        """Семантический поиск с опциональной фильтрацией по topic."""
        await self.ensure_collection(collection_name)

        qdrant_filter = None
        if topic_filter:
            qdrant_filter = Filter(
                must=[
                    FieldCondition(
                        key="topic",
                        match=MatchValue(value=topic_filter),
                    )
                ]
            )

        try:
            hits = await self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=limit,
                query_filter=qdrant_filter,
                with_payload=True,
            )
            results = []
            for hit in hits:
                p = hit.payload or {}
                results.append(
                    SearchResult(
                        id=p.get("doc_id", str(hit.id)),
                        score=round(hit.score, 4),
                        url=p.get("url", ""),
                        title=p.get("title", ""),
                        text=p.get("text", ""),
                        topic=p.get("topic", ""),
                        subtopic=p.get("subtopic", ""),
                        chunk_index=p.get("chunk_index", 0),
                    )
                )
            return results
        except Exception as e:
            print(f"[VectorService] search error: {e}")
            return []

    async def list_collections(self):
        try:
            resp = await self.client.get_collections()
            result = []
            for c in resp.collections:
                info = await self.client.get_collection(c.name)
                result.append({
                    "name": c.name,
                    "points_count": info.points_count or 0,
                })
            return result
        except Exception as e:
            print(f"[VectorService] list_collections error: {e}")
            return []

    async def delete_collection(self, collection_name: str) -> bool:
        try:
            await self.client.delete_collection(collection_name)
            return True
        except Exception as e:
            print(f"[VectorService] delete_collection error: {e}")
            return False


vector_service = VectorService()