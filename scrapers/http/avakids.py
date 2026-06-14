"""
AVAKids HTTP scraper: sitemap index → product detail pages → JSON-LD extraction.
"""

import asyncio
import logging
import re
import json
import xml.etree.ElementTree as ET
from typing import List

from .client import AsyncScraperClient, CsvWriter, run_tasks
from utils import standardize_price, standardize_sold

logger = logging.getLogger(__name__)

PRODUCT_SITEMAP_INDEX = 'https://www.avakids.com/sitemap-product.xml'


def parse_sitemap_index(xml_text: str) -> List[str]:
    """Parse a sitemap index XML. Returns list of sub-sitemap URLs."""
    urls = []
    try:
        xml_text = xml_text.replace('xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"', 'xmlns="http://a"')
        root = ET.fromstring(xml_text)
        for sitemap in root.findall('{http://a}sitemap'):
            loc = sitemap.find('{http://a}loc')
            if loc is not None and loc.text:
                urls.append(loc.text.strip())
    except ET.ParseError as e:
        logger.warning(f"Sitemap index parse error: {e}")
    return urls


def parse_product_sitemap(xml_text: str) -> List[str]:
    """Parse a product sitemap XML. Returns list of product URLs."""
    urls = []
    try:
        root = ET.fromstring(xml_text)
        ns = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        for url_elem in root.findall('ns:url', ns):
            loc = url_elem.find('ns:loc', ns)
            if loc is not None and loc.text:
                href = loc.text.strip()
                if '/sp-' not in href:  # Skip promo pages
                    urls.append(href)
    except ET.ParseError:
        # Try with namespace hack
        try:
            xml_fixed = re.sub(r'xmlns="[^"]*"', 'xmlns="http://a"', xml_text, count=1)
            root = ET.fromstring(xml_fixed)
            for url_elem in root.findall('{http://a}url'):
                loc = url_elem.find('{http://a}loc')
                if loc is not None and loc.text:
                    href = loc.text.strip()
                    if '/sp-' not in href:
                        urls.append(href)
        except ET.ParseError as e:
            logger.warning(f"Product sitemap parse error: {e}")
    return urls


def extract_avakids_jsonld(html: str, url: str) -> dict:
    """Extract product data from AVAKids JSON-LD Product schema."""
    result = {'name': None, 'price': None, 'sold': None, 'url': url}
    try:
        blocks = re.findall(
            r'<script\s+type="application/ld\+json"[^>]*>(.*?)</script>',
            html, re.DOTALL
        )
        for block in blocks:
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
                break
    except Exception as e:
        logger.debug(f"AVAKids JSON-LD parse error for {url}: {e}")
    return result


async def handle_avakids_product(url: str, client: AsyncScraperClient, writer: CsvWriter):
    """Fetch an AVAKids product page and write to CSV."""
    html = await client.fetch(url)
    if not html:
        return

    data = extract_avakids_jsonld(html, url)
    if data['name']:
        await writer.write_row(
            name=data['name'],
            price=data['price'] or '',
            sold=data['sold'] or '',
            url=data['url'],
        )


async def scrape_avakids(
    client: AsyncScraperClient,
    writer: CsvWriter,
    max_products: int = 0,
):
    """
    Scrape AVAKids products.

    Args:
        client: AsyncScraperClient instance
        writer: CsvWriter instance
        max_products: Max products to scrape (0 = all)
    """
    logger.info("=== AVAKids: Parsing sitemap index ===")

    # Step 1: Get sitemap index
    xml_text = await client.fetch(PRODUCT_SITEMAP_INDEX)
    if not xml_text:
        logger.warning("Failed to fetch sitemap index, trying sitemap.xml")
        xml_text = await client.fetch('https://www.avakids.com/sitemap.xml')

    if not xml_text:
        logger.error("Cannot access AVAKids sitemaps")
        return

    sub_sitemaps = parse_sitemap_index(xml_text)
    logger.info(f"Found {len(sub_sitemaps)} sub-sitemaps")

    # Step 2: Collect all product URLs
    all_urls = []
    for i, sub_url in enumerate(sub_sitemaps):
        if max_products and len(all_urls) >= max_products:
            break
        sub_xml = await client.fetch(sub_url)
        if sub_xml:
            urls = parse_product_sitemap(sub_xml)
            all_urls.extend(urls)
            logger.info(f"  Sitemap {i+1}/{len(sub_sitemaps)}: {len(urls)} URLs (total: {len(all_urls)})")
        if i > 0 and i % 20 == 0:
            await asyncio.sleep(1)  # Don't hammer the sitemap server

    if max_products:
        all_urls = all_urls[:max_products]

    logger.info(f"Total product URLs: {len(all_urls)}")

    # Step 3: Fetch product pages
    await run_tasks(client, all_urls, handle_avakids_product, writer, batch_size=100)

    client.log_stats()
    logger.info(f"AVAKids done: {writer.count} products written")
