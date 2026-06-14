#!/usr/bin/env python3
"""
Main scraper orchestrator for collecting product data from multiple Vietnamese e-commerce sites.
"""

import logging
import pandas as pd
from datetime import datetime
from pathlib import Path
from config import WEBSITES, HEADLESS, TIMEOUT, IMPLICIT_WAIT, OUTPUT_FOLDER, COLUMNS
from scrapers import BibomartScraper, AVAKidsScraper, KidsPlazaScraper, ConCungScraper

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ProductScraperOrchestrator:
    """Orchestrate scraping from multiple websites."""
    
    def __init__(self, headless: bool = True, timeout: int = 10, implicit_wait: int = 10):
        self.headless = headless
        self.timeout = timeout
        self.implicit_wait = implicit_wait
        self.scrapers = {
            'bibomart': BibomartScraper,
            'avakids': AVAKidsScraper,
            'kidsplaza': KidsPlazaScraper,
            'concung': ConCungScraper
        }
        self.all_products = []
    
    def scrape_all(self, num_products_per_site: int = 10):
        """
        Scrape products from all configured websites.
        
        Args:
            num_products_per_site: Number of products to scrape from each site
        """
        logger.info("Starting scraping process...")
        
        for site_key, ScraperClass in self.scrapers.items():
            try:
                site_config = WEBSITES.get(site_key)
                if not site_config:
                    logger.warning(f"No configuration found for {site_key}")
                    continue
                
                logger.info(f"\n{'='*60}")
                logger.info(f"Scraping {site_config['name']} ({site_config['url']})")
                logger.info(f"{'='*60}")
                
                scraper = ScraperClass(
                    headless=self.headless,
                    timeout=self.timeout
                )
                
                try:
                    products = scraper.scrape_products(
                        site_config['url'],
                        num_products=num_products_per_site
                    )
                    
                    logger.info(f"Successfully scraped {len(products)} products from {site_config['name']}")
                    self.all_products.extend(products)
                    
                except Exception as e:
                    logger.error(f"Error scraping {site_config['name']}: {e}")
                
                finally:
                    scraper.close()
            
            except Exception as e:
                logger.error(f"Error setting up scraper for {site_key}: {e}")
        
        logger.info(f"\n{'='*60}")
        logger.info(f"Scraping complete. Total products: {len(self.all_products)}")
        logger.info(f"{'='*60}\n")
    
    def save_to_csv(self, filename: str = None) -> str:
        """
        Save scraped products to CSV file.
        
        Args:
            filename: Output filename (default: products_YYYYMMDD_HHMMSS.csv)
        
        Returns:
            Path to saved file
        """
        if not self.all_products:
            logger.warning("No products to save")
            return None
        
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"products_{timestamp}.csv"
        
        filepath = Path(OUTPUT_FOLDER) / filename
        
        # Create DataFrame
        df = pd.DataFrame(self.all_products)
        
        # Ensure columns are in correct order
        df = df[COLUMNS]
        
        # Save to CSV
        df.to_csv(filepath, index=False, encoding='utf-8')
        logger.info(f"Products saved to {filepath}")
        
        # Display summary
        print("\n" + "="*60)
        print("SCRAPING SUMMARY")
        print("="*60)
        print(df.to_string(index=False))
        print("\n" + "="*60)
        
        return str(filepath)
    
    def get_products_dataframe(self) -> pd.DataFrame:
        """Get products as a pandas DataFrame."""
        if not self.all_products:
            return pd.DataFrame(columns=COLUMNS)
        
        df = pd.DataFrame(self.all_products)
        return df[COLUMNS]


def main():
    """Main execution function."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Scrape product data from Vietnamese e-commerce sites'
    )
    parser.add_argument(
        '--headless',
        type=bool,
        default=True,
        help='Run browser in headless mode (default: True)'
    )
    parser.add_argument(
        '--products-per-site',
        type=int,
        default=10,
        help='Number of products to scrape per site (default: 10)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='Output filename (default: products_YYYYMMDD_HHMMSS.csv)'
    )
    parser.add_argument(
        '--timeout',
        type=int,
        default=TIMEOUT,
        help='Timeout for element waiting (default: 10)'
    )
    
    args = parser.parse_args()
    
    # Create output directory
    Path(OUTPUT_FOLDER).mkdir(parents=True, exist_ok=True)
    
    # Run scraper
    orchestrator = ProductScraperOrchestrator(
        headless=args.headless,
        timeout=args.timeout
    )
    
    orchestrator.scrape_all(num_products_per_site=args.products_per_site)
    filepath = orchestrator.save_to_csv(args.output)
    
    logger.info(f"✓ Scraping completed successfully!")
    logger.info(f"✓ Output file: {filepath}")


if __name__ == '__main__':
    main()
