#!/usr/bin/env python3
"""Direct Selenium-based selector finder with minimal overhead."""
import sys
import time
sys.path.insert(0, '/home/nttin/work/product-scraper')

from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium import webdriver
import os

def quick_test(url, site_name, timeout=8):
    """Quick test of a website."""
    print(f"\n{'='*60}")
    print(f"Testing: {site_name}")
    print(f"URL: {url}")
    print(f"{'='*60}")
    
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-gpu')
    options.add_argument('--disable-dev-shm-usage')
    options.binary_location = '/usr/bin/chromium'
    
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(timeout)
    driver.implicitly_wait(2)
    
    try:
        print("Loading page...")
        driver.get(url)
        time.sleep(1)
        
        # Test container selectors
        containers = [
            ('div[class*="product"]', 'div[class*="product"]'),
            ('.product', '.product'),
            ('[data-product]', '[data-product]'),
        ]
        
        found_selector = None
        for sel, desc in containers:
            try:
                elems = driver.find_elements(By.CSS_SELECTOR, sel)
                if elems:
                    print(f"✓ {sel}: {len(elems)} items")
                    if not found_selector or len(elems) < 50:
                        found_selector = sel
            except Exception as e:
                print(f"✗ {sel}: {e}")
        
        if found_selector:
            print(f"\nUsing: {found_selector}")
            prods = driver.find_elements(By.CSS_SELECTOR, found_selector)
            
            # Try first product
            if prods:
                elem = prods[0]
                print("\nFirst product details:")
                
                for tag in ['h3', 'h2', 'h1', 'a']:
                    try:
                        e = elem.find_element(By.TAG_NAME, tag)
                        text = e.text.strip()
                        if text and len(text) > 3:
                            print(f"  Name ({tag}): {text[:50]}")
                            break
                    except:
                        pass
                
                for cls in ['.price', '[data-price]', '.product-price']:
                    try:
                        e = elem.find_element(By.CSS_SELECTOR, cls)
                        text = e.text.strip()
                        if text:
                            print(f"  Price ({cls}): {text}")
                            break
                    except:
                        pass
    
    except Exception as e:
        print(f"Error: {e}")
    
    finally:
        driver.quit()

if __name__ == '__main__':
    try:
        quick_test('https://bibomart.com.vn', 'Bibo Mart')
        quick_test('https://www.avakids.com', 'AVAKids')
        quick_test('https://www.kidsplaza.vn', 'Kids Plaza')
    except KeyboardInterrupt:
        print("\nCancelled")
