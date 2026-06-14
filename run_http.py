#!/usr/bin/env python3
"""
HTTP-only product scraper orchestrator.
Usage:
  python run_http.py --site kidsplaza --max 100
  python run_http.py --site concung --max 500 --concurrency 30
  python run_http.py --all --max 1000
"""

import asyncio
import argparse
import logging
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import OUTPUT_FOLDER
from scrapers.http.client import AsyncScraperClient, CsvWriter
from scrapers.http.kidsplaza import scrape_kidsplaza
from scrapers.http.concung import scrape_concung
from scrapers.http.avakids import scrape_avakids
from scrapers.http.bibomart import scrape_bibomart

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

SCRAPERS = {
    'kidsplaza': ('Kids Plaza', scrape_kidsplaza),
    'concung': ('Con Cung', scrape_concung),
    'avakids': ('AVAKids', scrape_avakids),
    'bibomart': ('Bibo Mart', scrape_bibomart),
}


async def main():
    parser = argparse.ArgumentParser(description='HTTP product scraper')
    parser.add_argument('--site', type=str, help='Site to scrape (kidsplaza, concung, avakids, bibomart)')
    parser.add_argument('--all', action='store_true', help='Scrape all sites')
    parser.add_argument('--max', type=int, default=0, help='Max products to scrape (0 = unlimited)')
    parser.add_argument('--concurrency', type=int, default=20, help='Concurrent requests (default: 20)')
    parser.add_argument('--rate-limit', type=float, default=0.3, help='Delay between requests to same domain (default: 0.3s)')
    parser.add_argument('--output', type=str, default=None, help='Output file path')
    args = parser.parse_args()

    if not args.site and not args.all:
        parser.error('Specify --site or --all')

    sites = list(SCRAPERS.keys()) if args.all else [args.site]

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    Path(OUTPUT_FOLDER).mkdir(parents=True, exist_ok=True)

    for site_key in sites:
        if site_key not in SCRAPERS:
            logger.error(f"Unknown site: {site_key}. Options: {list(SCRAPERS.keys())}")
            continue

        site_name, scrape_fn = SCRAPERS[site_key]

        output_path = args.output or Path(OUTPUT_FOLDER) / f'{site_key}_{timestamp}.csv'
        if args.all and not args.output:
            output_path = Path(OUTPUT_FOLDER) / f'{site_key}_{timestamp}.csv'

        writer = CsvWriter(Path(output_path))
        await writer.write_header()

        logger.info(f"\n{'='*60}")
        logger.info(f"Scraping {site_name}")
        logger.info(f"  Max products: {args.max if args.max else 'unlimited'}")
        logger.info(f"  Concurrency: {args.concurrency}")
        logger.info(f"  Output: {output_path}")
        logger.info(f"{'='*60}\n")

        async with AsyncScraperClient(
            concurrency=args.concurrency,
            rate_limit=args.rate_limit,
        ) as client:
            try:
                await scrape_fn(client, writer, max_products=args.max)
            except Exception as e:
                logger.error(f"Error scraping {site_name}: {e}", exc_info=True)

        logger.info(f"\n{site_name}: {writer.count} products saved to {output_path}\n")

    logger.info("All done!")


if __name__ == '__main__':
    asyncio.run(main())
