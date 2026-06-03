import asyncio
from functools import lru_cache
from typing import Union

import numpy as np
from sentence_transformers import SentenceTransformer

from src.config import settings


class EmbeddingService:
    """
    BGE-M3 embedding service.
    Replaces XLM-Roberta с ручным mean pooling на нормальную sentence-transformers модель.
    BGE-M3 — мультиязычная, поддерживает русский, размер вектора 1024.
    """

    def __init__(self):
        self._model: SentenceTransformer | None = None

    def load(self):
        if self._model is None:
            print(f"[EmbeddingService] Loading {settings.model_name}...")
            self._model = SentenceTransformer(
                settings.model_name,
                device="cpu",         
            )
            print("[EmbeddingService] Model loaded.")
        return self._model

    @property
    def model(self) -> SentenceTransformer:
        return self.load()

    def encode(self, texts: Union[str, list[str]]) -> np.ndarray:
        """Синхронное кодирование текста/списка текстов."""
        if isinstance(texts, str):
            texts = [texts]
        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,  
            batch_size=8,
            show_progress_bar=False,
        )
        return embeddings

    async def encode_async(self, texts: Union[str, list[str]]) -> np.ndarray:
        """Асинхронная обёртка — запускает encode в thread pool."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.encode, texts)

    def chunk_text(self, text: str) -> list[str]:
        """
        Разбивает длинный текст на чанки с перекрытием.
        Нужно чтобы не терять хвост статьи (BGE-M3 max 8192 токенов,
        но лучше держать чанки ~400 слов для качества поиска).
        """
        words = text.split()
        chunks = []
        step = settings.chunk_size - settings.chunk_overlap

        for i in range(0, len(words), step):
            chunk = " ".join(words[i : i + settings.chunk_size])
            if chunk.strip():
                chunks.append(chunk)
            if i + settings.chunk_size >= len(words):
                break

        return chunks if chunks else [text]


embedding_service = EmbeddingService()