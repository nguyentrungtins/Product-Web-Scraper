#!/usr/bin/env python3
"""
Ultra-fast selector investigation using Selenium with BeautifulSoup.
"""

import time
import json
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium import webdriver
from bs4 import BeautifulSoup
import os
import sys

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


def setup_driver():
    """Setup Chrome WebDriver with system chromium."""
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--disable-images')  # Disable images to speed up
    options.add_argument('--disable-extensions')
    options.add_argument('--disable-plugins')
    options.add_argument('--no-first-run')
    options.add_argument('--no-default-browser-check')
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    
    options.binary_location = '/usr/bin/chromium'
    
    try:
        driver = webdriver.Chrome(options=options)
        driver.set_page_load_timeout(10)
        driver.set_script_timeout(5)
        driver.implicitly_wait(2)
        return driver
    except Exception as e:
        logger.error(f"Failed to create driver: {e}")
        sys.exit(1)


def inspect_website(url, name):
    """Inspect website using Selenium + BeautifulSoup."""
    logger.info(f"\n{'='*70}")
    logger.info(f"Investigating: {name} ({url})")
    logger.info(f"{'='*70}")
    
    driver = None
    try:
        driver = setup_driver()
        logger.info("Loading page...")
        
        # Set faster JavaScript execution
        driver.execute_cdp_cmd('Network.emulateNetworkConditions', {
            "offline": False,
            "downloadThroughput": 1000000,
            "uploadThroughput": 1000000,
            "latency": 0
        })
        
        driver.get(url)
        time.sleep(1)  # Minimal wait
        
        # Get page HTML
        html = driver.page_source
        soup = BeautifulSoup(html, 'html.parser')
        
        # Find product containers
        results = {
            'website': name,
            'url': url,
            'selectors': {},
            'samples': []
        }
        
        # Try common product selectors
        product_containers = [
            ('div[class*="product"]', 'div with class containing "product"'),
            ('[data-product]', 'element with data-product attribute'),
            ('[data-productid]', 'element with data-productid attribute'),
            ('div[class*="item"]', 'div with class containing "item"'),
            ('.product-item', '.product-item'),
            ('.product-card', '.product-card'),
        ]
        
        best_selector = None
        best_count = 0
        
        logger.info("Testing selectors:")
        for selector, desc in product_containers:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                count = len(elements)
                if count > 0:
                    logger.info(f"  ✓ {selector}: {count} elements")
                    # Prefer selectors with moderate counts (not too many, not too few)
                    if 5 <= count <= 100 and count > best_count:
                        best_count = count
                        best_selector = selector
            except:
                pass
        
        if not best_selector:
            logger.info("  ✗ No suitable selectors found")
            return results
        
        logger.info(f"\nSelected container: {best_selector} ({best_count} items)")
        results['selectors']['product_container'] = best_selector
        
        # Extract first 3 products
        logger.info("\nExtracting products:")
        products = driver.find_elements(By.CSS_SELECTOR, best_selector)
        
        for idx in range(min(3, len(products))):
            try:
                elem = products[idx]
                product = {}
                
                # Try name selectors
                name_found = False
                for name_sel in ['h3', 'h2', '.product-name', '.name', 'a']:
                    if name_found:
                        break
                    try:
                        name_elem = elem.find_element(By.CSS_SELECTOR, name_sel)
                        text = name_elem.text.strip()
                        if text and len(text) > 5:
                            product['name'] = text[:70]
                            if not results['selectors'].get('product_name'):
                                results['selectors']['product_name'] = name_sel
                            name_found = True
                    except:
                        pass
                
                # Try price selectors
                price_found = False
                for price_sel in ['.price', '[data-price]', '.product-price', '.sale-price']:
                    if price_found:
                        break
                    try:
                        price_elem = elem.find_element(By.CSS_SELECTOR, price_sel)
                        text = price_elem.text.strip()
                        if text:
                            product['price'] = text
                            if not results['selectors'].get('product_price'):
                                results['selectors']['product_price'] = price_sel
                            price_found = True
                    except:
                        pass
                
                # Try sold selectors
                sold_found = False
                for sold_sel in ['.sold', '.sold-count', '.quantity-sold']:
                    if sold_found:
                        break
                    try:
                        sold_elem = elem.find_element(By.CSS_SELECTOR, sold_sel)
                        text = sold_elem.text.strip()
                        if text:
                            product['sold'] = text
                            if not results['selectors'].get('product_sold'):
                                results['selectors']['product_sold'] = sold_sel
                            sold_found = True
                    except:
                        pass
                
                # Try to get URL
                try:
                    link = elem.find_element(By.CSS_SELECTOR, 'a[href]')
                    href = link.get_attribute('href')
                    if href:
                        product['url'] = href
                        if not results['selectors'].get('product_url'):
                            results['selectors']['product_url'] = 'a[href]'
                except:
                    pass
                
                if product.get('name'):
                    results['samples'].append(product)
                    logger.info(f"  {idx + 1}. {product['name'][:50]}")
            
            except Exception as e:
                logger.warning(f"  Error extracting product {idx}: {str(e)[:50]}")
        
        logger.info(f"Successfully extracted: {len(results['samples'])} products")
        
        return results
    
    except Exception as e:
        logger.error(f"Error: {str(e)[:100]}")
        return {'website': name, 'url': url, 'error': str(e)}
    
    finally:
        if driver:
            driver.quit()


def main():
    websites = [
        ('https://bibomart.com.vn', 'Bibo Mart'),
        ('https://www.avakids.com', 'AVAKids'),
        ('https://www.kidsplaza.vn', 'Kids Plaza'),
    ]
    
    results = []
    for url, name in websites:
        result = inspect_website(url, name)
        if result:
            results.append(result)
        time.sleep(0.5)  # Small delay between tests
    
    # Save results
    output_file = '/tmp/opencode/selector_results.json'
    os.makedirs('/tmp/opencode', exist_ok=True)
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    logger.info(f"\n{'='*70}")
    logger.info(f"Results saved to: {output_file}")
    logger.info(f"{'='*70}\n")
    
    # Print summary
    for result in results:
        if 'error' in result:
            logger.info(f"{result['website']}: ERROR - {result['error']}")
        else:
            logger.info(f"{result['website']}:")
            if result['selectors']:
                logger.info(f"  Container: {result['selectors'].get('product_container', 'N/A')}")
                logger.info(f"  Name: {result['selectors'].get('product_name', 'N/A')}")
                logger.info(f"  Price: {result['selectors'].get('product_price', 'N/A')}")
                logger.info(f"  Sold: {result['selectors'].get('product_sold', 'N/A')}")
            logger.info(f"  Extracted: {len(result['samples'])} products\n")


if __name__ == '__main__':
    main()
