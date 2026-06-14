from selenium.webdriver.common.by import By
import logging
import re
import json
from typing import List, Dict
from .base_scraper import BaseScraper
from utils import standardize_price, standardize_sold

logger = logging.getLogger(__name__)


class ConCungScraper(BaseScraper):
    """Scraper for Con Cung website."""

    def __init__(self, headless: bool = True, timeout: int = 10):
        super().__init__(headless, timeout)
        self.source_name = 'Con Cung'

    def scrape_products(self, url: str, num_products: int = 10) -> List[Dict]:
        self.get_page(url)
        products = []

        try:
            self.wait_for_element(By.CSS_SELECTOR, 'div.product-item', timeout=15)
            for _ in range(5):
                self.scroll_page(1.0)

            product_elements = self.driver.find_elements(By.CSS_SELECTOR, 'div.product-item')
            logger.info(f"Found {len(product_elements)} product elements")

            for product_elem in product_elements:
                if len(products) >= num_products:
                    break
                try:
                    product_data = self._extract_product_info(product_elem)
                    if product_data:
                        products.append(product_data)
                        logger.info(f"Scraped: {product_data['Product Name']}")
                except Exception as e:
                    pass

        except Exception as e:
            logger.error(f"Error scraping Con Cung: {e}")

        return products

    def _extract_product_info(self, element) -> Dict:
        try:
            name = None
            try:
                h3 = element.find_element(By.TAG_NAME, 'h3')
                name = (h3.get_attribute('innerText') or h3.text).strip()
            except:
                try:
                    a = element.find_element(By.CSS_SELECTOR, 'a[href][title]')
                    name = a.get_attribute('title').strip()
                except:
                    pass

            if not name:
                return None

            price = None
            try:
                price_el = element.find_element(By.CSS_SELECTOR, 'span.product-price')
                pt = (price_el.get_attribute('innerText') or price_el.text).strip()
                if pt:
                    price = standardize_price(pt)
            except:
                pass

            sold = None
            try:
                sold_el = element.find_element(By.CSS_SELECTOR, '.sold, .da-ban, [data-sold]')
                sold = standardize_sold(sold_el.text.strip())
            except:
                pass

            url = None
            try:
                a = element.find_element(By.CSS_SELECTOR, 'a[href*="concung.com"]')
                url = a.get_attribute('href')
            except:
                try:
                    a = element.find_element(By.CSS_SELECTOR, 'a[href]')
                    href = a.get_attribute('href')
                    url = href if href.startswith('http') else 'https://www.concung.com' + href
                except:
                    pass

            return {
                'Product Name': name,
                'Selling Price': price,
                'Sold': sold,
                'Product URL': url,
                'Source': self.source_name
            }

        except Exception as e:
            return None
