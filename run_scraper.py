#!/usr/bin/env python3
"""Quick product scraper - run all sites and save CSV."""

import pandas as pd
import logging
from datetime import datetime
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(name)s - %(message)s')
logger = logging.getLogger(__name__)

from config import OUTPUT_FOLDER, COLUMNS
from scrapers.concung_scraper import ConCungScraper
from scrapers.kidsplaza_scraper import KidsPlazaScraper
from scrapers.avakids_scraper import AVAKidsScraper
from scrapers.bibomart_scraper import BibomartScraper

SITE_CONFIGS = [
    (ConCungScraper, 'https://www.concung.com'),
    (KidsPlazaScraper, 'https://www.kidsplaza.vn'),
    (AVAKidsScraper, 'https://www.avakids.com'),
    (BibomartScraper, 'https://bibomart.com.vn'),
]

all_products = []

for ScraperClass, url in SITE_CONFIGS:
    name = ScraperClass.__name__.replace('Scraper', '')
    logger.info(f"\n=== {name} ===")
    scraper = None
    try:
        scraper = ScraperClass(headless=True, timeout=10)
        prods = scraper.scrape_products(url, num_products=100000000000)
        logger.info(f"Got {len(prods)} products from {name}")
        all_products.extend(prods)
    except Exception as e:
        logger.error(f"Failed {name}: {e}")
    finally:
        if scraper:
            try:
                scraper.close()
            except:
                pass

logger.info(f"\nTotal: {len(all_products)} products collected")

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
filepath = Path(OUTPUT_FOLDER) / f"products_{timestamp}.csv"
Path(OUTPUT_FOLDER).mkdir(parents=True, exist_ok=True)

if all_products:
    df = pd.DataFrame(all_products)
    df = df[COLUMNS]
    df.to_csv(filepath, index=False, encoding='utf-8-sig')
    logger.info(f"Saved {len(all_products)} products to {filepath}")
    print(f"\nCSV saved: {filepath}")
    print(df.to_string(index=False, max_rows=20))
else:
    logger.warning("No products collected!")
