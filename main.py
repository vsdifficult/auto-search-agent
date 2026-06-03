from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.service import router
from src.core.services.embedding_service import embedding_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    embedding_service.load()
    yield


app = FastAPI(
    title="Auto Search Agent API",
    description="Локальный семантический поиск на BGE-M3 + Qdrant",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")


@app.get("/")
async def root():
    return {"service": "Auto Search Agent", "docs": "/docs"}