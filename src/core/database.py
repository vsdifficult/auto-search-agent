from qdrant_client import QdrantClient, AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

from qdrant_client import QdrantClient, AsyncQdrantClient

class QrantBuild: 
    def __init__(self, host: str | None = None, port: int | None = None, use_async: bool = True) -> None: 
        if not (host and port):
            self.url = ":memory:"
            self.client = QdrantClient(url=self.url)
        else:
            self.url = f"http://{host}:{port}"
            if use_async:
                self.client = AsyncQdrantClient(url=self.url)
            else:
                self.client = QdrantClient(url=self.url)

    async def health_check(self) -> bool: 
        try:
            if isinstance(self.client, AsyncQdrantClient):
                await self.client.get_collections()
            else:
                self.client.get_collections()
            return True
        except Exception as e:
            print(f"Database connection failed: {e}")
            return False

    def get_client(self) -> QdrantClient | AsyncQdrantClient:
        """
        Builds, configures, and returns the underlying Qdrant client instance.
        """
        return self.client


class QdrantDataBaseManager: 
    def __init__(self, client_factory: QrantBuild):
        self.db = client_factory.get_client()

    async def create_collection(self, collection_name: str, size: int, distance: Distance = Distance.COSINE) -> bool:
        """Creates a collection. Handles both sync and async client structures."""
        try:
            vector_config = VectorParams(size=size, distance=distance)
            
            if isinstance(self.db, AsyncQdrantClient):
                await self.db.create_collection(
                    collection_name=collection_name,
                    vectors_config=vector_config
                )
            else:
                self.db.create_collection(
                    collection_name=collection_name,
                    vectors_config=vector_config
                )
            return True
        except Exception as e:
            print(f"Failed to create collection {collection_name}: {e}")
            return False

    async def upsert_points(self, collection_name: str, points: list[PointStruct]) -> bool:
        """Inserts or updates vector points into the target collection."""
        try:
            if isinstance(self.db, AsyncQdrantClient):
                await self.db.upsert(collection_name=collection_name, points=points)
            else:
                self.db.upsert(collection_name=collection_name, points=points)
            return True
        except Exception as e:
            print(f"Failed to upsert points into {collection_name}: {e}")
            return False
