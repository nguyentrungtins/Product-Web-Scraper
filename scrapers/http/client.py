"""
Async HTTP client for product scraping with rate limiting, retries, and CSV streaming.
"""

import asyncio
import logging
import csv
import random
import json
import time
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import urlparse

import aiohttp
import aiofiles

logger = logging.getLogger(__name__)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'vi-VN,vi;q=0.9,en;q=0.8',
    'Accept-Encoding': 'gzip, deflate, br',
    'DNT': '1',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'none',
    'Sec-Fetch-User': '?1',
    'Cache-Control': 'max-age=0',
}

JSON_HEADERS = {**HEADERS, 'Accept': 'application/json, text/plain, */*'}
XML_HEADERS = {**HEADERS, 'Accept': 'application/xml, text/xml, */*'}


class AsyncScraperClient:
    """Async HTTP client with rate limiting, retries, and CSV streaming."""

    def __init__(
        self,
        concurrency: int = 20,
        rate_limit: float = 0.3,
        max_retries: int = 3,
        timeout: int = 30,
    ):
        self.concurrency = concurrency
        self.rate_limit = rate_limit
        self.max_retries = max_retries
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self._semaphore = asyncio.Semaphore(concurrency)
        self._domain_locks = {}
        self._last_request = {}
        self._session: Optional[aiohttp.ClientSession] = None
        self._request_count = 0
        self._success_count = 0
        self._fail_count = 0

    async def __aenter__(self):
        connector = aiohttp.TCPConnector(
            limit=self.concurrency * 2,
            ttl_dns_cache=300,
            force_close=False,
        )
        self._session = aiohttp.ClientSession(
            connector=connector,
            headers=HEADERS,
            timeout=self.timeout,
        )
        return self

    async def __aexit__(self, *args):
        if self._session:
            await self._session.close()

    def _domain(self, url: str) -> str:
        return urlparse(url).netloc

    async def _rate_limit_wait(self, domain: str):
        """Enforce rate limiting per domain with jitter, using a per-domain lock."""
        if domain not in self._domain_locks:
            self._domain_locks[domain] = asyncio.Lock()
        async with self._domain_locks[domain]:
            now = time.monotonic()
            last = self._last_request.get(domain, 0)
            wait = self.rate_limit - (now - last)
            if wait > 0:
                await asyncio.sleep(wait + random.uniform(0, self.rate_limit * 0.5))
            self._last_request[domain] = time.monotonic()

    async def fetch(self, url: str, headers: dict = None, retries: int = None) -> Optional[str]:
        """Fetch a URL with retries, returning text content or None on failure."""
        if retries is None:
            retries = self.max_retries

        domain = self._domain(url)

        # Rate limit BEFORE acquiring semaphore so slots aren't wasted
        await self._rate_limit_wait(domain)

        headers = dict(HEADERS if headers is None else headers)
        parsed = urlparse(url)
        headers.setdefault('Referer', f'{parsed.scheme}://{parsed.netloc}/')

        async with self._semaphore:
            for attempt in range(retries + 1):
                try:
                    async with self._session.get(url, headers=headers) as resp:
                        if resp.status == 200:
                            raw = await resp.read()
                            text = None
                            for encoding in ('utf-8', 'latin-1', 'cp1252'):
                                try:
                                    text = raw.decode(encoding)
                                    break
                                except UnicodeDecodeError:
                                    continue
                            if text is None:
                                text = raw.decode('utf-8', errors='replace')
                            self._success_count += 1
                            self._request_count += 1
                            return text
                        elif resp.status == 404:
                            self._fail_count += 1
                            self._request_count += 1
                            return None
                        elif resp.status in (429, 503):
                            wait = 2 ** attempt + random.uniform(0, 1)
                            logger.warning(
                                f"HTTP {resp.status} for {url} (attempt {attempt + 1}/{retries + 1}), "
                                f"waiting {wait:.1f}s"
                            )
                            await asyncio.sleep(wait)
                        else:
                            logger.warning(
                                f"HTTP {resp.status} for {url} (attempt {attempt + 1}/{retries + 1})"
                            )
                            if attempt < retries:
                                await asyncio.sleep(1 + random.uniform(0, 1))
                except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as e:
                    exc_name = type(e).__name__
                    if attempt < retries:
                        wait = 2 ** attempt + random.uniform(0, 1)
                        logger.warning(
                            f"{exc_name} for {url} (attempt {attempt + 1}/{retries + 1}), "
                            f"waiting {wait:.1f}s: {e}"
                        )
                        await asyncio.sleep(wait)
                    else:
                        self._fail_count += 1
                        self._request_count += 1
                        logger.warning(
                            f"{exc_name} for {url} after {retries + 1} attempts: {e}"
                        )
                        return None

            self._fail_count += 1
            self._request_count += 1
            logger.warning(f"Exhausted retries for {url} (non-2xx after {retries + 1} attempts)")
            return None

    async def fetch_json(self, url: str) -> Optional[dict]:
        """Fetch a URL and parse JSON response."""
        text = await self.fetch(url, headers=JSON_HEADERS)
        if text:
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return None
        return None

    def log_stats(self):
        logger.info(
            f"Requests: {self._request_count} total, "
            f"{self._success_count} success, "
            f"{self._fail_count} failed"
        )


class CsvWriter:
    """Async CSV writer that appends rows to a file."""

    COLUMNS = ['Product Name', 'Selling Price', 'Sold', 'Product URL']

    def __init__(self, filepath: Path):
        self.filepath = filepath
        self._count = 0
        self._lock = asyncio.Lock()

    async def write_header(self):
        async with aiofiles.open(self.filepath, 'w', encoding='utf-8-sig', newline='') as f:
            await f.write(','.join(f'"{c}"' for c in self.COLUMNS) + '\n')

    async def write_row(self, name: str, price: str, sold: str, url: str):
        """Write a single product row. Escapes commas in values."""
        row = [
            name.replace('"', '""') if name else '',
            price or '',
            sold or '',
            url or '',
        ]
        async with self._lock:
            async with aiofiles.open(self.filepath, 'a', encoding='utf-8-sig', newline='') as f:
                await f.write(','.join(f'"{v}"' for v in row) + '\n')
            self._count += 1

    @property
    def count(self):
        return self._count


async def run_tasks(
    client: AsyncScraperClient,
    urls: list,
    handler: Callable,
    writer: CsvWriter,
    batch_size: int = 100,
):
    """
    Process URLs in batches, calling handler(url, client, writer) for each.

    handler signature: async def handler(url: str, client: AsyncScraperClient, writer: CsvWriter) -> None
    """
    total = len(urls)
    for i in range(0, total, batch_size):
        batch = urls[i:i + batch_size]
        tasks = [handler(url, client, writer) for url in batch]
        await asyncio.gather(*tasks, return_exceptions=True)

        percent = min(100, int((i + len(batch)) / total * 100))
        logger.info(
            f"Progress: {i + len(batch)}/{total} ({percent}%) | "
            f"Products: {writer.count} | "
            f"OK: {client._success_count} | Fail: {client._fail_count}"
        )
