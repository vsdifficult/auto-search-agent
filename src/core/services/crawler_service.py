import asyncio
from dataclasses import dataclass
from typing import Optional
from uuid import uuid4

import httpx
import trafilatura
from playwright.async_api import async_playwright

from src.models.agent_schemas import IndexedDocument


@dataclass
class CrawledPage:
    url: str
    title: str
    text: str


class CrawlerService:
    """
    Краулер на Playwright (для JS-сайтов) + Trafilatura для извлечения текста.
    Умеет делать web-поиск через DuckDuckGo и парсить страницы результатов.
    """

    async def fetch_page(self, url: str) -> Optional[CrawledPage]:
        """Загружает страницу через Playwright, извлекает текст через Trafilatura."""
        try:
            async with async_playwright() as pw:
                browser = await pw.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(url, timeout=20_000, wait_until="domcontentloaded")
                html = await page.content()
                title = await page.title()
                await browser.close()

            text = trafilatura.extract(
                html,
                include_comments=False,
                include_tables=True,
                no_fallback=False,
            )

            if not text or len(text.strip()) < 100:
                return None

            return CrawledPage(url=url, title=title or url, text=text.strip())

        except Exception as e:
            print(f"[CrawlerService] fetch_page error for {url}: {e}")
            return None

    async def fetch_simple(self, url: str) -> Optional[CrawledPage]:
        """Быстрый HTTP-фетч без Playwright (для простых страниц)."""
        try:
            async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
                resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
                html = resp.text

            text = trafilatura.extract(html, include_comments=False)
            if not text or len(text.strip()) < 100:
                return None

            # Извлечь заголовок из HTML
            import re
            title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
            title = title_match.group(1).strip() if title_match else url

            return CrawledPage(url=url, title=title, text=text.strip())
        except Exception as e:
            print(f"[CrawlerService] fetch_simple error for {url}: {e}")
            return None

    async def search_web(self, query: str, max_results: int = 5) -> list[str]:
        """
        Поиск через DuckDuckGo HTML (без API-ключей).
        Возвращает список URL для дальнейшего краулинга.
        """
        search_url = f"https://html.duckduckgo.com/html/?q={query.replace(' ', '+')}"
        try:
            async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
                resp = await client.get(
                    search_url,
                    headers={"User-Agent": "Mozilla/5.0 (compatible; ASA/1.0)"},
                )
                html = resp.text

            import re
            # DuckDuckGo HTML возвращает ссылки в формате //duckduckgo.com/l/?uddg=URL
            urls = re.findall(r'uddg=(https?[^&"]+)', html)
            from urllib.parse import unquote
            urls = [unquote(u) for u in urls]

            # Убрать технические ссылки DDG
            urls = [u for u in urls if "duckduckgo.com" not in u]
            return urls[:max_results]
        except Exception as e:
            print(f"[CrawlerService] search_web error: {e}")
            return []

    async def crawl_and_prepare(
        self,
        url: str,
        topic: str,
        subtopic: str,
    ) -> list[IndexedDocument]:
        """
        Краулит URL и возвращает список IndexedDocument (один на страницу, текст целиком).
        Разбивку на чанки делает EmbeddingService.
        """
        page = await self.fetch_simple(url)
        if page is None:
            page = await self.fetch_page(url)  # fallback на Playwright
        if page is None:
            return []

        doc_id = str(uuid4())
        return [
            IndexedDocument(
                id=doc_id,
                url=page.url,
                title=page.title,
                text=page.text,
                topic=topic,
                subtopic=subtopic,
                chunk_index=0,
            )
        ]


# Синглтон
crawler_service = CrawlerService()