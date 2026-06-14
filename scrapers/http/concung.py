"""
Con Cung HTTP scraper: category listing pages → productpid JS objects.
"""

import logging
import re
import json
from typing import List

from .client import AsyncScraperClient, CsvWriter
from utils import standardize_price, standardize_sold

logger = logging.getLogger(__name__)

_SITEMAP_URL = 'https://concung.com/sitemap.xml'
_SITEMAP_HEADERS = {
    'Accept': 'application/xml, text/xml, */*',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
}
_FALLBACK_URLS = [
    'https://concung.com/sua-bot-101586.html',
    'https://concung.com/bim-ta-khuyen-mai-101587.html',
    'https://concung.com/do-dung-me-va-be-101594.html',
    'https://concung.com/vitamin-va-suc-khoe-101598.html',
    'https://concung.com/tam-goi-toan-than-101591.html',
    'https://concung.com/sua-tuoi-cac-loai-101590.html',
]


def parse_concung_sitemap(xml_text: str) -> List[str]:
    """Parse Con Cung sitemap via regex. Returns list of listing page URLs.

    Only matches single-segment paths (e.g. /do-choi-em-be-1013.html),
    excluding product detail pages (e.g. /category/product-456.html).
    """
    urls = []
    xml_text = re.sub(r'[^\x09\x0A\x0D\x20-\x7E\x80-\xFF]', '', xml_text)
    for match in re.finditer(
        r'<loc>\s*(https?://concung\.com/([a-z0-9\-]+)-\d+\.html)\s*</loc>',
        xml_text,
    ):
        urls.append(match.group(1).strip())
    if not urls:
        logger.warning("No listing pages found in sitemap via regex extraction")
    seen = set()
    unique = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            unique.append(u)
    return unique


def extract_productpid_objects(html: str) -> List[dict]:
    """Extract all productpid JS objects from listing page HTML."""
    products = []
    pattern = r'var\s+productpid_\d+_(\d+)\s*=\s*(\{[^}]+\})\s*;'
    matches = re.findall(pattern, html)

    for product_id, json_str in matches:
        try:
            fixed = json_str.strip().rstrip(';')
            data = json.loads(fixed)
            products.append(data)
        except json.JSONDecodeError:
            try:
                fixed = re.sub(r"'", '"', json_str.strip())
                data = json.loads(fixed)
                products.append(data)
            except json.JSONDecodeError:
                pass

    return products


def extract_product_from_pid(data: dict) -> dict:
    """Extract standardized product fields from a productpid object."""
    price_raw = str(data.get('real_price', data.get('price', '')))
    sold_raw = data.get('text_buy', '')
    return {
        'name': data.get('product_name', ''),
        'price': standardize_price(price_raw),
        'sold': standardize_sold(sold_raw) if sold_raw else None,
        'url': data.get('url_link', ''),
    }


async def _fetch_page(
    url: str,
    client: AsyncScraperClient,
    writer: CsvWriter,
) -> int:
    """Fetch a listing page, write products to CSV. Returns count written."""
    html = await client.fetch(url)
    if not html:
        return 0

    products = extract_productpid_objects(html)
    if not products:
        return 0

    count = 0
    for data in products:
        product = extract_product_from_pid(data)
        if product['name']:
            await writer.write_row(
                name=product['name'],
                price=product['price'] or '',
                sold=product['sold'] or '',
                url=product['url'],
            )
            count += 1
    return count


async def scrape_concung(
    client: AsyncScraperClient,
    writer: CsvWriter,
    max_products: int = 0,
):
    """
    Scrape Con Cung products from listing pages.

    Two-phase strategy:
      1. Fetch page 1 of every listing category. Track which are productive.
      2. Paginate only productive categories from page 2 onward.
    """
    logger.info("=== Con Cung: Discovering listing pages ===")

    xml_text = await client.fetch(_SITEMAP_URL, headers=_SITEMAP_HEADERS)
    listing_urls = []
    if xml_text:
        listing_urls = parse_concung_sitemap(xml_text)
        logger.info(f"Found {len(listing_urls)} listing pages in sitemap")

    if not listing_urls:
        listing_urls = list(_FALLBACK_URLS)
        logger.info(f"Using {len(listing_urls)} fallback listing pages")

    logger.info(f"Phase 1: fetching page 1 of {len(listing_urls)} categories")

    productive = []
    for base_url in listing_urls:
        if max_products and writer.count >= max_products:
            break
        n = await _fetch_page(base_url, client, writer)
        if n > 0:
            productive.append(base_url)
            logger.debug(f"  {base_url}: {n} products")

    logger.info(
        f"Phase 1 done: {writer.count} products from "
        f"{len(productive)}/{len(listing_urls)} productive categories"
    )

    if not productive:
        client.log_stats()
        logger.info(f"Con Cung done: {writer.count} products written")
        return

    if max_products and writer.count >= max_products:
        client.log_stats()
        logger.info(f"Con Cung done: {writer.count} products written")
        return

    logger.info(f"Phase 2: paginating {len(productive)} productive categories")

    for base_url in productive:
        if max_products and writer.count >= max_products:
            break

        empty_pages = 0
        for page in range(2, 50):
            if max_products and writer.count >= max_products:
                break
            if empty_pages >= 3:
                break

            paginated_url = f"{base_url}?page={page}"
            prev_count = writer.count
            n = await _fetch_page(paginated_url, client, writer)
            if n == 0:
                empty_pages += 1
            else:
                logger.info(f"  Page {page}: {n} products")
                empty_pages = 0

    client.log_stats()
    logger.info(f"Con Cung done: {writer.count} products written")
