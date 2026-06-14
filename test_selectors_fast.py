#!/usr/bin/env python3
"""
Quick selector investigation script using Selenium in headless mode.
"""

import time
import json
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium import webdriver
import os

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
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--start-maximized')
    options.add_argument('--disable-images')  # Disable image loading to speed up
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    
    chromium_paths = ['/usr/sbin/chromium', '/usr/bin/chromium', '/usr/bin/google-chrome']
    for path in chromium_paths:
        if os.path.exists(path):
            options.binary_location = path
            break
    
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(15)
    driver.implicitly_wait(5)
    return driver


def get_all_classes(element):
    """Get all classes from an element."""
    try:
        return element.get_attribute('class') or ''
    except:
        return ''


def inspect_website(url, name):
    """Inspect website and find selectors."""
    logger.info(f"\n{'='*80}")
    logger.info(f"INVESTIGATING: {name}")
    logger.info(f"URL: {url}")
    logger.info(f"{'='*80}")
    
    driver = None
    try:
        driver = setup_driver()
        logger.info("Driver created, loading page...")
        driver.get(url)
        logger.info("Page loaded, waiting for DOM...")
        time.sleep(2)
        
        # Get page source
        page_source = driver.page_source.lower()
        
        # Try to find product container
        product_selectors = [
            'div[class*="product"]',
            '.product',
            '.product-item',
            '[data-product]',
            '[data-productid]',
            '.item',
            '[class*="item"]',
            '.goods-item',
            '[class*="goods"]',
        ]
        
        found_selector = None
        found_count = 0
        
        for selector in product_selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if len(elements) > 0:
                    logger.info(f"  ✓ Selector '{selector}': {len(elements)} elements")
                    if found_count < len(elements):
                        found_count = len(elements)
                        found_selector = selector
            except:
                pass
        
        if not found_selector:
            logger.info("  ✗ Could not find product container")
            return None
        
        logger.info(f"\n  Using container: '{found_selector}' ({found_count} products)")
        
        # Scroll a bit to trigger lazy loading
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1)
        
        # Get products again after scroll
        products = driver.find_elements(By.CSS_SELECTOR, found_selector)
        logger.info(f"  After scroll: {len(products)} products")
        
        # Extract from first 3 products
        sample_products = []
        for i in range(min(3, len(products))):
            try:
                elem = products[i]
                product_data = {}
                
                # Extract name
                for name_sel in ['h3', 'h2', 'h1', '.product-name', '.name', '[data-name]', 'a[title]']:
                    try:
                        name_elem = elem.find_element(By.CSS_SELECTOR, name_sel)
                        text = name_elem.text.strip()
                        if text and len(text) > 5:
                            product_data['name'] = text[:60]
                            product_data['name_selector'] = name_sel
                            break
                    except:
                        pass
                
                # Extract price
                for price_sel in ['.price', '[data-price]', '.product-price', '.sale-price', '.cost']:
                    try:
                        price_elem = elem.find_element(By.CSS_SELECTOR, price_sel)
                        text = price_elem.text.strip()
                        if text:
                            product_data['price'] = text
                            product_data['price_selector'] = price_sel
                            break
                    except:
                        pass
                
                # Extract sold
                for sold_sel in ['.sold', '.sold-count', '.quantity-sold', '[data-sold]']:
                    try:
                        sold_elem = elem.find_element(By.CSS_SELECTOR, sold_sel)
                        text = sold_elem.text.strip()
                        if text:
                            product_data['sold'] = text
                            product_data['sold_selector'] = sold_sel
                            break
                    except:
                        pass
                
                # Extract URL
                try:
                    link = elem.find_element(By.CSS_SELECTOR, 'a[href]')
                    href = link.get_attribute('href')
                    if href:
                        product_data['url'] = href
                        product_data['url_selector'] = 'a[href]'
                except:
                    pass
                
                if product_data.get('name'):
                    sample_products.append(product_data)
                    logger.info(f"    Product {i+1}: {product_data['name'][:50]}")
            
            except Exception as e:
                logger.warning(f"    Error: {e}")
        
        logger.info(f"\n  Extracted: {len(sample_products)} products")
        
        return {
            'website': name,
            'url': url,
            'product_container': found_selector,
            'product_count': found_count,
            'samples': sample_products
        }
    
    except Exception as e:
        logger.error(f"Error: {e}")
        return None
    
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
    
    # Save results
    output_file = '/tmp/opencode/selector_results.json'
    os.makedirs('/tmp/opencode', exist_ok=True)
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    logger.info(f"\n{'='*80}")
    logger.info("Results saved to: " + output_file)
    logger.info(f"{'='*80}\n")
    
    # Print summary
    for result in results:
        logger.info(f"{result['website']}:")
        logger.info(f"  Container: {result['product_container']}")
        logger.info(f"  Products found: {result['product_count']}")
        logger.info(f"  Samples extracted: {len(result['samples'])}")
        if result['samples']:
            logger.info(f"  Selectors:")
            sample = result['samples'][0]
            if 'name_selector' in sample:
                logger.info(f"    Name: {sample['name_selector']}")
            if 'price_selector' in sample:
                logger.info(f"    Price: {sample['price_selector']}")
            if 'sold_selector' in sample:
                logger.info(f"    Sold: {sample['sold_selector']}")
            if 'url_selector' in sample:
                logger.info(f"    URL: {sample['url_selector']}")
        logger.info()


if __name__ == '__main__':
    main()
