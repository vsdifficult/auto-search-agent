from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    model_name: str = "BAAI/bge-m3"
    embedding_dim: int = 1024
    chunk_size: int = 400
    chunk_overlap: int = 80
    default_collection: str = "documents"

    class Config:
        env_file = ".env"


settings = Settings()