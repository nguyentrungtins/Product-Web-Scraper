"""
Kids Plaza HTTP scraper: sitemap → product detail pages → JSON-LD extraction.
"""

import asyncio
import logging
import re
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Tuple

from .client import AsyncScraperClient, CsvWriter, run_tasks, JSON_HEADERS, XML_HEADERS
from utils import standardize_price, standardize_sold

logger = logging.getLogger(__name__)

SITEMAP_URLS = [
    'https://www.kidsplaza.vn/sitemap-0.xml',
    'https://www.kidsplaza.vn/media/google_sitemap_1.xml',
]


def parse_kidsplaza_sitemap(xml_text: str) -> List[Tuple[str, str]]:
    """Parse Kids Plaza sitemap XML. Returns list of (product_name, product_url)."""
    products = []
    try:
        root = ET.fromstring(xml_text)
        ns = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9',
              'image': 'http://www.google.com/schemas/sitemap-image/1.1'}
        for url_elem in root.findall('ns:url', ns):
            loc = url_elem.find('ns:loc', ns)
            img_title = url_elem.find('image:image/image:title', ns)
            if loc is not None and img_title is not None and loc.text:
                href = loc.text.strip()
                if not href.endswith('.html'):
                    continue
                # Skip category/brand pages (short URLs without product detail)
                path = href.replace('https://www.kidsplaza.vn/', '').replace('.html', '')
                if len(path.split('/')) > 1:
                    continue
                # Extract name from image title: "Mua {name} giá tốt ngay tại KidsPlaza"
                title = img_title.text.strip()
                name = title.replace('Mua ', '').replace(' giá tốt ngay tại KidsPlaza', '').strip()
                if name and len(name) > 5:
                    products.append((name, href))
    except ET.ParseError as e:
        logger.warning(f"XML parse error: {e}")
    return products


def extract_jsonld_product(html: str, url: str) -> dict:
    """Extract product data from JSON-LD Product schema in HTML."""
    result = {'name': None, 'price': None, 'sold': None, 'url': url}
    try:
        ld_blocks = re.findall(
            r'<script\s+type="application/ld\+json"[^>]*>(.*?)</script>',
            html, re.DOTALL
        )
        for block in ld_blocks:
            try:
                data = json.loads(block.strip())
            except json.JSONDecodeError:
                continue
            if isinstance(data, dict) and data.get('@type') == 'Product':
                result['name'] = data.get('name', '')
                offers = data.get('offers', {})
                if isinstance(offers, dict):
                    price = offers.get('price', 0)
                    if price:
                        result['price'] = standardize_price(str(price))
                elif isinstance(offers, list) and offers:
                    price = offers[0].get('price', 0)
                    if price:
                        result['price'] = standardize_price(str(price))
                aggr = data.get('aggregateRating', {})
                if aggr and aggr.get('reviewCount'):
                    result['sold'] = standardize_sold(f"({aggr['reviewCount']})")
                break
    except Exception as e:
        logger.debug(f"JSON-LD parse error for {url}: {e}")

    # Fallback: try microdata meta tags
    if not result['price']:
        m = re.search(r'<meta\s+itemProp="price"\s+content="(\d+)"', html)
        if m:
            result['price'] = standardize_price(m.group(1))
    if not result['sold']:
        m = re.search(r'<meta\s+itemProp="reviewCount"\s+content="(\d+)"', html)
        if m:
            result['sold'] = standardize_sold(f"({m.group(1)})")

    return result


async def handle_product(url: str, client: AsyncScraperClient, writer: CsvWriter, sitemap_name: str = None):
    """Fetch a product page and write to CSV."""
    html = await client.fetch(url)
    if not html:
        return

    data = extract_jsonld_product(html, url)

    name = data['name']
    if not name:
        return

    await writer.write_row(
        name=name,
        price=data['price'] or '',
        sold=data['sold'] or '',
        url=data['url'],
    )


async def scrape_kidsplaza(
    client: AsyncScraperClient,
    writer: CsvWriter,
    max_products: int = 0,
):
    """
    Scrape Kids Plaza products.

    Args:
        client: AsyncScraperClient instance
        writer: CsvWriter instance
        max_products: Max products to scrape (0 = all)
    """
    logger.info("=== Kids Plaza: Parsing sitemap ===")

    all_products = []
    for sitemap_url in SITEMAP_URLS:
        xml_text = await client.fetch(sitemap_url, headers=XML_HEADERS)
        if xml_text:
            products = parse_kidsplaza_sitemap(xml_text)
            logger.info(f"Found {len(products)} products in {sitemap_url}")
            all_products.extend(products)
            if max_products and len(all_products) >= max_products * 2:
                break

    if max_products:
        all_products = all_products[:max_products]

    logger.info(f"Total URLs to scrape: {len(all_products)}")

    # Convert to list of URLs only for run_tasks
    urls = [url for _, url in all_products]
    seen_urls = set()

    async def process(url, client, writer):
        if url in seen_urls:
            return
        seen_urls.add(url)
        await handle_product(url, client, writer)

    await run_tasks(client, urls, process, writer, batch_size=100)

    client.log_stats()
    logger.info(f"Kids Plaza done: {writer.count} products written")
