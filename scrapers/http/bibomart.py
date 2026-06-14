"""
Bibo Mart HTTP scraper: sitemap → Gatsby page-data JSON → product data.
"""

import asyncio
import logging
import re
import json
import xml.etree.ElementTree as ET
from typing import List, Tuple
from urllib.parse import urlparse

from .client import AsyncScraperClient, CsvWriter, run_tasks, JSON_HEADERS
from utils import standardize_price, standardize_sold

logger = logging.getLogger(__name__)

SITEMAP_URL = 'https://bibomart.com.vn/sitemap.xml'
BASE_URL = 'https://bibomart.com.vn'


def parse_bibomart_sitemap(xml_text: str) -> List[str]:
    """Parse Bibo Mart sitemap XML. Returns list of page URLs."""
    urls = []
    try:
        root = ET.fromstring(xml_text)
        ns = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        for url_elem in root.findall('ns:url', ns):
            loc = url_elem.find('ns:loc', ns)
            if loc is not None and loc.text:
                href = loc.text.strip()
                if href == BASE_URL or href.endswith('/'):
                    continue
                urls.append(href)
    except ET.ParseError:
        # Try with namespace remapping
        try:
            xml_fixed = re.sub(r'xmlns="[^"]*"', 'xmlns="http://a"', xml_text, count=1)
            root = ET.fromstring(xml_fixed)
            for url_elem in root.findall('{http://a}url'):
                loc = url_elem.find('{http://a}loc')
                if loc is not None and loc.text:
                    href = loc.text.strip()
                    if href != BASE_URL and not href.endswith('/'):
                        urls.append(href)
        except ET.ParseError as e:
            logger.warning(f"Bibo Mart sitemap parse error: {e}")
    return urls


def url_to_slug(url: str) -> str:
    """Extract slug from URL for page-data lookup."""
    path = urlparse(url).path.strip('/')
    return path


def extract_product_from_pagedata(data: dict, url: str) -> dict:
    """Extract product fields from Gatsby page-data JSON."""
    result = {'name': None, 'price': None, 'sold': None, 'url': url}

    try:
        result_data = data.get('result', {})

        # Try multiple paths where product data might live
        msg = None
        for path in ['data', 'serverData', 'pageContext']:
            candidate = result_data.get(path, {})
            if isinstance(candidate, dict) and candidate.get('product'):
                msg = candidate
                break

        if not msg:
            # Check if serverData or data wraps the actual data
            for outer in ['serverData', 'data']:
                outer_data = result_data.get(outer, {})
                if isinstance(outer_data, dict):
                    for inner in ['message', 'data', 'productData']:
                        candidate = outer_data.get(inner, {})
                        if isinstance(candidate, dict) and candidate.get('product'):
                            msg = candidate
                            break
                    if msg:
                        break

        if not msg:
            # Check serverData.message (actual Bibo Mart structure)
            sd = result_data.get('serverData', {})
            if isinstance(sd, dict):
                msg = sd.get('message', {})
                if not isinstance(msg, dict) or not msg.get('product'):
                    msg = None

        if not msg:
            # Last resort: check if result_data itself has product
            if result_data.get('product'):
                msg = result_data

        if not msg or not msg.get('product'):
            return result

        result['name'] = msg.get('name', '')
        price_data = msg.get('price', {})
        if isinstance(price_data, dict):
            discount_price = price_data.get('discount', 0)
            if discount_price:
                result['price'] = standardize_price(str(discount_price))
            elif price_data.get('raw', 0):
                result['price'] = standardize_price(str(price_data['raw']))

    except Exception as e:
        logger.debug(f"page-data parse error for {url}: {e}")

    return result


async def handle_bibomart_url(url: str, client: AsyncScraperClient, writer: CsvWriter):
    """Fetch Bibo Mart page-data JSON and write product if found."""
    slug = url_to_slug(url)
    page_data_url = f'{BASE_URL}/page-data/{slug}/page-data.json'

    data = await client.fetch_json(page_data_url)
    if not data:
        return

    product = extract_product_from_pagedata(data, url)
    if product['name']:
        await writer.write_row(
            name=product['name'],
            price=product['price'] or '',
            sold=product['sold'] or '',
            url=product['url'],
        )


async def scrape_bibomart(
    client: AsyncScraperClient,
    writer: CsvWriter,
    max_products: int = 0,
):
    """
    Scrape Bibo Mart products via Gatsby page-data.

    Args:
        client: AsyncScraperClient instance
        writer: CsvWriter instance
        max_products: Max products to scrape (0 = all)
    """
    logger.info("=== Bibo Mart: Parsing sitemap ===")

    xml_text = await client.fetch(SITEMAP_URL)
    if not xml_text:
        logger.error("Failed to fetch Bibo Mart sitemap")
        return

    urls = parse_bibomart_sitemap(xml_text)
    logger.info(f"Found {len(urls)} URLs in sitemap")

    # Filter to product-like URLs (brand/category pages come first in sitemap)
    product_urls = [
        u for u in urls
        if re.search(r'/[a-z0-9\-]+-\d+\.html$', u)
        or '/san-pham' in u
        or any(c.isdigit() for c in u.split('/')[-1])
    ]
    remaining_urls = [u for u in urls if u not in product_urls]

    # Prioritize product URLs, then try remaining if we need more
    all_urls = product_urls + remaining_urls
    logger.info(f"Product-like URLs: {len(product_urls)}, Total: {len(all_urls)}")

    if max_products:
        all_urls = all_urls[:max_products * 5]  # Need extra since some page-data returns non-product

    logger.info(f"Checking {len(all_urls)} URLs for product pages...")

    await run_tasks(client, all_urls, handle_bibomart_url, writer, batch_size=100)

    client.log_stats()
    logger.info(f"Bibo Mart done: {writer.count} products written")
