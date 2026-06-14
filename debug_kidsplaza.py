from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time, re

options = Options()
options.add_argument('--headless=new')
options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')
options.binary_location = '/usr/sbin/chromium'

driver = webdriver.Chrome(options=options)
driver.implicitly_wait(10)

try:
    driver.get('https://www.kidsplaza.vn')
    time.sleep(5)
    driver.execute_script('window.scrollTo(0, 2000)')
    time.sleep(2)
    
    source = driver.page_source
    
    # Check for JSON-LD and structured data
    ld_json = re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', source, re.DOTALL)
    print(f"Found {len(ld_json)} LD+JSON blocks")
    for block in ld_json[:3]:
        if 'Product' in block:
            print(f"  PRODUCT JSON: {block[:200]}")
    
    # Check for __NEXT_DATA__
    if '__NEXT_DATA__' in source:
        print("Found __NEXT_DATA__")
    
    # Check for RSC payload
    rsc_matches = re.findall(r'self\.__next_f\.push\(\[1,"(\d+:T[^"]+)"\]\)', source)
    print(f"Found {len(rsc_matches)} RSC payload references")
    
    # Use JS to find product cards efficiently
    products = driver.execute_script('''
        var results = [];
        var allElements = document.body.getElementsByTagName('*');
        for (var i = 0; i < allElements.length && results.length < 10; i++) {
            var el = allElements[i];
            if (el.children.length === 0) continue;
            var text = el.innerText || '';
            if (text.length < 30 || text.length > 500) continue;
            if (!text.includes("\\u0111")) continue;
            var hasSold = /\\(\\d+(?:\\.\\d+)*\\)/.test(text);
            if (hasSold) {
                // Check if any ancestor has a product link
                var parent = el;
                var hasProductLink = false;
                for (var j = 0; j < 5; j++) {
                    var links = parent.querySelectorAll('a[href*=".html"]');
                    for (var k = 0; k < links.length; k++) {
                        var h = links[k].href;
                        if (h.includes('kidsplaza.vn') && !h.includes('/blog/')) {
                            hasProductLink = h;
                            break;
                        }
                    }
                    if (hasProductLink) break;
                    parent = parent.parentElement;
                    if (!parent) break;
                }
                if (hasProductLink) {
                    results.push({text: text.substring(0, 200), url: hasProductLink});
                }
            }
        }
        return results;
    ''')
    
    print(f"\nFound {len(products)} product cards via JS:")
    for p in products[:10]:
        print(f"  Text: {p['text'][:150]}")
        print(f"  URL: {p['url']}")
        print()
    
finally:
    driver.quit()
