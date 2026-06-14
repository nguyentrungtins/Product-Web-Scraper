from selenium.webdriver.common.by import By
import logging
import re
from typing import List, Dict
from .base_scraper import BaseScraper
from utils import standardize_price, standardize_sold

logger = logging.getLogger(__name__)


class KidsPlazaScraper(BaseScraper):
    """Scraper for Kids Plaza website (Next.js RSC)."""

    def __init__(self, headless: bool = True, timeout: int = 10):
        super().__init__(headless, timeout)
        self.source_name = 'Kids Plaza'

    def scrape_products(self, url: str, num_products: int = 10) -> List[Dict]:
        self.get_page(url)
        products = []

        try:
            self.wait_for_element(By.CSS_SELECTOR, 'a[href*=".html"]', timeout=15)
            for _ in range(3):
                self.scroll_page(1.0)

            products = self._extract_via_js(num_products * 3)

        except Exception as e:
            logger.error(f"Error scraping Kids Plaza: {e}")

        return products[:num_products]

    def _extract_via_js(self, limit: int) -> List[Dict]:
        """Extract products using JavaScript for efficiency."""
        products = []
        seen = set()

        try:
            raw = self.driver.execute_script("""
                var results = [];
                var all = document.body.getElementsByTagName('*');
                var seenUrls = {};
                
                for (var i = 0; i < all.length && Object.keys(seenUrls).length < arguments[0]; i++) {
                    var el = all[i];
                    if (el.children.length === 0) continue;
                    var text = el.innerText || '';
                    if (text.length < 30 || text.length > 500) continue;
                    if (!text.includes("\\u0111")) continue;
                    
                    var soldMatch = text.match(/\\((\\d+(?:\\.\\d+)*)\\)/);
                    if (!soldMatch) continue;
                    
                    var parent = el;
                    var productUrl = null;
                    for (var j = 0; j < 6; j++) {
                        var links = parent.querySelectorAll('a[href*=".html"]');
                        for (var k = 0; k < links.length; k++) {
                            var h = links[k].href;
                            if (h.includes('kidsplaza.vn') && !h.includes('/blog/') && !h.includes('/search')) {
                                productUrl = h;
                                break;
                            }
                        }
                        if (productUrl) break;
                        parent = parent.parentElement;
                        if (!parent) break;
                    }
                    
                    if (productUrl && !seenUrls[productUrl]) {
                        seenUrls[productUrl] = true;
                        results.push({text: text, url: productUrl});
                    }
                }
                return results;
            """, limit)

            for item in raw:
                text = item['text']
                url = item['url']

                lines = [l.strip() for l in text.split('\n') if l.strip()]

                # Product name: first line longer than 10 chars that's not price, brand, stock, or image
                name = None
                skip_words = ('product image', 'sale', 'hot', 'còn', 'mua', 'chi tiết')
                for line in lines:
                    if len(line) < 12:
                        continue
                    if 'đ' in line:
                        continue
                    if line.lower().startswith('by '):
                        continue
                    if any(line.lower().startswith(w) for w in skip_words):
                        continue
                    name = line
                    break

                if not name:
                    continue

                # Price: first line with đ (sale price)
                price = None
                for line in lines:
                    if 'đ' in line:
                        match = re.search(r'([\d.,]+)đ', line)
                        if match:
                            price = standardize_price(match.group(1) + 'đ')
                            break

                # Sold: number in parentheses
                sold = None
                for line in lines:
                    match = re.search(r'\((\d+(?:\.\d+)*)\)', line)
                    if match:
                        sold = standardize_sold(f"({match.group(1)})")
                        break

                if name and url not in seen:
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
            logger.warning(f"JS extraction failed: {e}")

        return products
