from selenium.webdriver.common.by import By
import logging
import re
import json
from typing import List, Dict
from .base_scraper import BaseScraper
from utils import standardize_price, standardize_sold

logger = logging.getLogger(__name__)


class AVAKidsScraper(BaseScraper):
    """Scraper for AVAKids website (Next.js SPA)."""

    def __init__(self, headless: bool = True, timeout: int = 10):
        super().__init__(headless, timeout)
        self.source_name = 'AVAKids'

    def scrape_products(self, url: str, num_products: int = 10) -> List[Dict]:
        self.get_page(url)
        products = []

        try:
            self.wait_for_element(By.CSS_SELECTOR, 'a[href]', timeout=15)
            for _ in range(3):
                self.scroll_page(1.0)

            products = self._extract_via_js(num_products * 3)

            if not products:
                products = self._extract_from_api(num_products)

        except Exception as e:
            logger.error(f"Error scraping AVAKids: {e}")

        return products[:num_products]

    def _extract_via_js(self, limit: int) -> List[Dict]:
        products = []
        seen = set()

        try:
            raw = self.driver.execute_script("""
                var results = [];
                var allLinks = document.querySelectorAll('a[href]');
                var seen = {};
                
                for (var i = 0; i < allLinks.length && Object.keys(seen).length < arguments[0]; i++) {
                    var a = allLinks[i];
                    var href = a.href;
                    if (!href.includes('avakids.com')) continue;
                    if (href.match(/\/(tim-kiem|gio-hang|checkout|ca-nhan|cms|sp-)\\//)) continue;
                    if (seen[href]) continue;
                    
                    var parent = a;
                    for (var j = 0; j < 6; j++) {
                        parent = parent.parentElement;
                        if (!parent) break;
                        var text = parent.innerText || '';
                        if (text.includes('\\u0111') && text.length > 30 && text.length < 600) {
                            seen[href] = true;
                            results.push({text: text, url: href});
                            break;
                        }
                    }
                }
                return results;
            """, limit)

            for item in raw:
                text = item['text']
                url = item['url']
                lines = [l.strip() for l in text.split('\n') if l.strip()]

                name = None
                for line in lines:
                    if len(line) > 12 and 'đ' not in line and not line.startswith('-'):
                        name = line
                        break

                if not name:
                    continue

                # Filter out non-product items
                skip_phrases = ['còn', 'vip', 'suất', 'đã bán']
                if any(name.lower().startswith(p) for p in skip_phrases):
                    continue
                if name.lower().startswith('vip'):
                    continue

                price = None
                for line in lines:
                    if 'đ' in line:
                        m = re.search(r'([\d.,]+)đ', line)
                        if m:
                            price = standardize_price(m.group(1) + 'đ')
                            break

                sold = None
                for line in lines:
                    m = re.search(r'\((\d+(?:\.\d+)*)\)', line)
                    if m:
                        sold = standardize_sold(f"({m.group(1)})")
                        break

                if url not in seen:
                    seen.add(url)
                    products.append({
                        'Product Name': name,
                        'Selling Price': price,
                        'Sold': sold,
                        'Product URL': url,
                        'Source': self.source_name
                    })
                    logger.info(f"Scraped: {name}")

        except Exception as e:
            logger.warning(f"AVAKids JS extraction failed: {e}")

        return products

    def _extract_from_api(self, num_products: int) -> List[Dict]:
        """Fallback: try to extract from Next.js data or API."""
        products = []
        try:
            # Check for __NEXT_DATA__
            raw = self.driver.execute_script("""
                var nd = document.getElementById('__NEXT_DATA__');
                return nd ? nd.textContent : null;
            """)
            if raw:
                data = json.loads(raw)
                props = data.get('props', {}).get('pageProps', {})
                for key in props:
                    val = props[key]
                    if isinstance(val, list):
                        for item in val[:num_products]:
                            if isinstance(item, dict) and item.get('name'):
                                products.append({
                                    'Product Name': item['name'],
                                    'Selling Price': standardize_price(str(item.get('price', ''))),
                                    'Sold': None,
                                    'Product URL': item.get('url', '') or f"https://www.avakids.com/{item.get('slug', '')}",
                                    'Source': self.source_name
                                })
                                logger.info(f"Scraped (API): {item['name']}")
        except Exception as e:
            logger.warning(f"AVAKids API fallback failed: {e}")

        return products
