#!/usr/bin/env python3
"""
Test script to investigate and extract CSS selectors from Vietnamese e-commerce websites.
Uses Selenium with system chromium to load pages and find correct selectors.
"""

import sys
import time
import json
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium import webdriver
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def setup_driver(headless=True):
    """Setup Chrome WebDriver with system chromium."""
    options = Options()
    
    if headless:
        options.add_argument('--headless=new')
    
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    
    # Set binary location to system chromium
    chromium_paths = [
        '/usr/sbin/chromium',
        '/usr/bin/chromium',
        '/usr/bin/google-chrome',
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    ]
    
    for path in chromium_paths:
        if os.path.exists(path):
            options.binary_location = path
            logger.info(f"Using Chromium at: {path}")
            break
    
    driver = webdriver.Chrome(options=options)
    driver.implicitly_wait(10)
    return driver


def test_bibomart():
    """Test Bibo Mart website."""
    logger.info("=" * 80)
    logger.info("TESTING: Bibo Mart (https://bibomart.com.vn)")
    logger.info("=" * 80)
    
    driver = setup_driver(headless=False)
    results = {
        'website': 'Bibo Mart',
        'url': 'https://bibomart.com.vn',
        'selectors': {},
        'sample_products': []
    }
    
    try:
        # Navigate to the website
        driver.get('https://bibomart.com.vn')
        logger.info("Page loaded, waiting for JavaScript to render...")
        time.sleep(3)
        
        # Try different selectors for product containers
        selector_candidates = [
            '.product',
            '.item',
            '[data-product]',
            '.product-item',
            '.product-card',
            '.product-container',
            'div[class*="product"]',
            '.item-product',
            '[class*="product-item"]',
            '.goods-item',
        ]
        
        found_container = None
        for selector in selector_candidates:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    logger.info(f"✓ Found {len(elements)} elements with '{selector}'")
                    found_container = selector
                    results['selectors']['product_container'] = selector
                    break
            except:
                continue
        
        if not found_container:
            logger.error("Could not find product container")
            return results
        
        # Scroll to load more products
        for _ in range(3):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)
        
        # Get product elements
        product_elements = driver.find_elements(By.CSS_SELECTOR, found_container)
        logger.info(f"Total product elements found: {len(product_elements)}")
        
        # Extract info from first 3 products
        for idx, elem in enumerate(product_elements[:3]):
            try:
                product_info = {}
                
                # Try to get product name
                name_selectors = ['h3', 'h2', '.product-name', '[data-name]', '.name', '.title', 'a[title]']
                for sel in name_selectors:
                    try:
                        name_elem = elem.find_element(By.CSS_SELECTOR, sel)
                        if name_elem.text.strip():
                            product_info['Product Name'] = name_elem.text.strip()
                            if 'name_selector' not in results['selectors']:
                                results['selectors']['product_name'] = sel
                            break
                    except:
                        continue
                
                # Try to get price
                price_selectors = ['.price', '[data-price]', '.product-price', '.sale-price', '[class*="price"]', '.cost']
                for sel in price_selectors:
                    try:
                        price_elem = elem.find_element(By.CSS_SELECTOR, sel)
                        if price_elem.text.strip():
                            product_info['Price'] = price_elem.text.strip()
                            if 'price_selector' not in results['selectors']:
                                results['selectors']['product_price'] = sel
                            break
                    except:
                        continue
                
                # Try to get sold quantity
                sold_selectors = ['.sold', '.quantity-sold', '[data-sold]', '.sold-count', '[class*="sold"]']
                for sel in sold_selectors:
                    try:
                        sold_elem = elem.find_element(By.CSS_SELECTOR, sel)
                        if sold_elem.text.strip():
                            product_info['Sold'] = sold_elem.text.strip()
                            if 'sold_selector' not in results['selectors']:
                                results['selectors']['product_sold'] = sel
                            break
                    except:
                        continue
                
                # Try to get URL
                url_selectors = ['a[href]']
                for sel in url_selectors:
                    try:
                        url_elem = elem.find_element(By.CSS_SELECTOR, sel)
                        url = url_elem.get_attribute('href')
                        if url:
                            product_info['URL'] = url
                            if 'url_selector' not in results['selectors']:
                                results['selectors']['product_url'] = sel
                            break
                    except:
                        continue
                
                if product_info.get('Product Name'):
                    results['sample_products'].append(product_info)
                    logger.info(f"  Product {idx + 1}: {product_info.get('Product Name')[:50]}")
            
            except Exception as e:
                logger.warning(f"Error extracting product {idx}: {e}")
        
        logger.info(f"Successfully extracted {len(results['sample_products'])} products")
    
    except Exception as e:
        logger.error(f"Error testing Bibo Mart: {e}")
    
    finally:
        driver.quit()
    
    return results


def test_avakids():
    """Test AVAKids website."""
    logger.info("=" * 80)
    logger.info("TESTING: AVAKids (https://www.avakids.com)")
    logger.info("=" * 80)
    
    driver = setup_driver(headless=False)
    results = {
        'website': 'AVAKids',
        'url': 'https://www.avakids.com',
        'selectors': {},
        'sample_products': []
    }
    
    try:
        # Navigate to the website
        driver.get('https://www.avakids.com')
        logger.info("Page loaded, waiting for JavaScript to render...")
        time.sleep(3)
        
        # Try different selectors for product containers
        selector_candidates = [
            '[data-testid*="product"]',
            '.product',
            '.product-item',
            '[data-product-id]',
            '.product-card',
            '.item',
            'div[class*="product"]',
            '[class*="product-item"]',
        ]
        
        found_container = None
        for selector in selector_candidates:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    logger.info(f"✓ Found {len(elements)} elements with '{selector}'")
                    found_container = selector
                    results['selectors']['product_container'] = selector
                    break
            except:
                continue
        
        if not found_container:
            logger.error("Could not find product container")
            return results
        
        # Scroll to load more products
        for _ in range(3):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)
        
        # Get product elements
        product_elements = driver.find_elements(By.CSS_SELECTOR, found_container)
        logger.info(f"Total product elements found: {len(product_elements)}")
        
        # Extract info from first 3 products
        for idx, elem in enumerate(product_elements[:3]):
            try:
                product_info = {}
                
                # Try to get product name
                name_selectors = ['h3', 'h2', '.product-name', '[data-name]', '.name', '.title', 'a[title]']
                for sel in name_selectors:
                    try:
                        name_elem = elem.find_element(By.CSS_SELECTOR, sel)
                        if name_elem.text.strip():
                            product_info['Product Name'] = name_elem.text.strip()
                            if 'name_selector' not in results['selectors']:
                                results['selectors']['product_name'] = sel
                            break
                    except:
                        continue
                
                # Try to get price
                price_selectors = ['.price', '[data-price]', '.product-price', '.sale-price', '[class*="price"]', '.cost']
                for sel in price_selectors:
                    try:
                        price_elem = elem.find_element(By.CSS_SELECTOR, sel)
                        if price_elem.text.strip():
                            product_info['Price'] = price_elem.text.strip()
                            if 'price_selector' not in results['selectors']:
                                results['selectors']['product_price'] = sel
                            break
                    except:
                        continue
                
                # Try to get sold quantity
                sold_selectors = ['.sold', '.quantity-sold', '[data-sold]', '.sold-count', '[class*="sold"]']
                for sel in sold_selectors:
                    try:
                        sold_elem = elem.find_element(By.CSS_SELECTOR, sel)
                        if sold_elem.text.strip():
                            product_info['Sold'] = sold_elem.text.strip()
                            if 'sold_selector' not in results['selectors']:
                                results['selectors']['product_sold'] = sel
                            break
                    except:
                        continue
                
                # Try to get URL
                url_selectors = ['a[href]']
                for sel in url_selectors:
                    try:
                        url_elem = elem.find_element(By.CSS_SELECTOR, sel)
                        url = url_elem.get_attribute('href')
                        if url:
                            product_info['URL'] = url
                            if 'url_selector' not in results['selectors']:
                                results['selectors']['product_url'] = sel
                            break
                    except:
                        continue
                
                if product_info.get('Product Name'):
                    results['sample_products'].append(product_info)
                    logger.info(f"  Product {idx + 1}: {product_info.get('Product Name')[:50]}")
            
            except Exception as e:
                logger.warning(f"Error extracting product {idx}: {e}")
        
        logger.info(f"Successfully extracted {len(results['sample_products'])} products")
    
    except Exception as e:
        logger.error(f"Error testing AVAKids: {e}")
    
    finally:
        driver.quit()
    
    return results


def test_kidsplaza():
    """Test Kids Plaza website."""
    logger.info("=" * 80)
    logger.info("TESTING: Kids Plaza (https://www.kidsplaza.vn)")
    logger.info("=" * 80)
    
    driver = setup_driver(headless=False)
    results = {
        'website': 'Kids Plaza',
        'url': 'https://www.kidsplaza.vn',
        'selectors': {},
        'sample_products': []
    }
    
    try:
        # Navigate to the website
        driver.get('https://www.kidsplaza.vn')
        logger.info("Page loaded, waiting for JavaScript to render...")
        time.sleep(3)
        
        # Try different selectors for product containers
        selector_candidates = [
            '[data-product]',
            '.product',
            '.item-product',
            '.product-item',
            '.product-card',
            '.item',
            'div[class*="product"]',
            '[class*="product-item"]',
            '.goods-item',
        ]
        
        found_container = None
        for selector in selector_candidates:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    logger.info(f"✓ Found {len(elements)} elements with '{selector}'")
                    found_container = selector
                    results['selectors']['product_container'] = selector
                    break
            except:
                continue
        
        if not found_container:
            logger.error("Could not find product container")
            return results
        
        # Scroll to load more products
        for _ in range(3):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)
        
        # Get product elements
        product_elements = driver.find_elements(By.CSS_SELECTOR, found_container)
        logger.info(f"Total product elements found: {len(product_elements)}")
        
        # Extract info from first 3 products
        for idx, elem in enumerate(product_elements[:3]):
            try:
                product_info = {}
                
                # Try to get product name
                name_selectors = ['h2', 'h3', '.product-name', '[data-name]', '.name', '.title', 'a[title]']
                for sel in name_selectors:
                    try:
                        name_elem = elem.find_element(By.CSS_SELECTOR, sel)
                        if name_elem.text.strip():
                            product_info['Product Name'] = name_elem.text.strip()
                            if 'name_selector' not in results['selectors']:
                                results['selectors']['product_name'] = sel
                            break
                    except:
                        continue
                
                # Try to get price
                price_selectors = ['.price', '[data-price]', '.product-price', '.sale-price', '[class*="price"]', '.cost']
                for sel in price_selectors:
                    try:
                        price_elem = elem.find_element(By.CSS_SELECTOR, sel)
                        if price_elem.text.strip():
                            product_info['Price'] = price_elem.text.strip()
                            if 'price_selector' not in results['selectors']:
                                results['selectors']['product_price'] = sel
                            break
                    except:
                        continue
                
                # Try to get sold quantity
                sold_selectors = ['.sold', '.quantity-sold', '[data-sold]', '.sold-count', '[class*="sold"]']
                for sel in sold_selectors:
                    try:
                        sold_elem = elem.find_element(By.CSS_SELECTOR, sel)
                        if sold_elem.text.strip():
                            product_info['Sold'] = sold_elem.text.strip()
                            if 'sold_selector' not in results['selectors']:
                                results['selectors']['product_sold'] = sel
                            break
                    except:
                        continue
                
                # Try to get URL
                url_selectors = ['a[href]']
                for sel in url_selectors:
                    try:
                        url_elem = elem.find_element(By.CSS_SELECTOR, sel)
                        url = url_elem.get_attribute('href')
                        if url:
                            product_info['URL'] = url
                            if 'url_selector' not in results['selectors']:
                                results['selectors']['product_url'] = sel
                            break
                    except:
                        continue
                
                if product_info.get('Product Name'):
                    results['sample_products'].append(product_info)
                    logger.info(f"  Product {idx + 1}: {product_info.get('Product Name')[:50]}")
            
            except Exception as e:
                logger.warning(f"Error extracting product {idx}: {e}")
        
        logger.info(f"Successfully extracted {len(results['sample_products'])} products")
    
    except Exception as e:
        logger.error(f"Error testing Kids Plaza: {e}")
    
    finally:
        driver.quit()
    
    return results


def main():
    """Run tests for all websites."""
    all_results = []
    
    # Test each website
    all_results.append(test_bibomart())
    all_results.append(test_avakids())
    all_results.append(test_kidsplaza())
    
    # Save results to file
    output_file = '/tmp/opencode/selector_results.json'
    os.makedirs('/tmp/opencode', exist_ok=True)
    with open(output_file, 'w') as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    
    logger.info(f"\nResults saved to {output_file}")
    
    # Print summary
    logger.info("\n" + "=" * 80)
    logger.info("SUMMARY")
    logger.info("=" * 80)
    for result in all_results:
        logger.info(f"\n{result['website']}:")
        logger.info(f"  Selectors found: {len(result['selectors'])}")
        logger.info(f"  Products extracted: {len(result['sample_products'])}")
        if result['selectors']:
            for key, value in result['selectors'].items():
                logger.info(f"    {key}: {value}")


if __name__ == '__main__':
    main()
