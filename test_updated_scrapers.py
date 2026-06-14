#!/usr/bin/env python3
"""Test the updated scrapers."""
import sys
sys.path.insert(0, '/home/nttin/work/product-scraper')

import logging
logging.basicConfig(level=logging.INFO, format='%(message)s')

from scrapers.bibomart_scraper import BibomartScraper
from scrapers.avakids_scraper import AVAKidsScraper
from scrapers.kidsplaza_scraper import KidsPlazaScraper

def test_scraper(scraper_class, url, site_name):
    """Test a scraper."""
    print(f"\n{'='*70}")
    print(f"Testing: {site_name}")
    print(f"{'='*70}")
    
    scraper = scraper_class(headless=True, timeout=15)
    try:
        print(f"Scraping {url}...")
        products = scraper.scrape_products(url, num_products=3)
        
        print(f"\nFound {len(products)} products:")
        for i, product in enumerate(products, 1):
            print(f"\n  {i}. {product.get('Product Name', 'N/A')[:60]}")
            print(f"     Price: {product.get('Selling Price', 'N/A')}")
            print(f"     Sold: {product.get('Sold', 'N/A')}")
            print(f"     URL: {product.get('Product URL', 'N/A')[:70]}")
        
        return len(products)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return 0
    finally:
        scraper.close()

if __name__ == '__main__':
    results = {}
    
    results['Bibo Mart'] = test_scraper(BibomartScraper, 'https://bibomart.com.vn', 'Bibo Mart')
    results['AVAKids'] = test_scraper(AVAKidsScraper, 'https://www.avakids.com', 'AVAKids')
    results['Kids Plaza'] = test_scraper(KidsPlazaScraper, 'https://www.kidsplaza.vn', 'Kids Plaza')
    
    print(f"\n\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")
    for site, count in results.items():
        status = "✓" if count >= 1 else "✗"
        print(f"{status} {site}: {count} products extracted")
