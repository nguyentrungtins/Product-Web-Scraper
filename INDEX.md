# Project Index - Product Web Scraper

## 📋 File Organization

### Root Directory (`~/work/product-scraper/`)

#### Main Scripts
- **`main.py`** - Entry point for scraping
  - Orchestrates scraping from all websites
  - Handles data aggregation
  - Exports to CSV
  - Usage: `python main.py [options]`

- **`test_setup.py`** - Verification script
  - Tests all dependencies
  - Validates configuration
  - Tests utility functions
  - Usage: `python test_setup.py`

- **`setup.sh`** - Automated setup
  - Creates virtual environment
  - Installs dependencies
  - Creates output directory
  - Usage: `bash setup.sh`

#### Core Modules
- **`config.py`** - Configuration management
  - Loads environment variables from .env
  - Defines website configurations
  - Sets up output settings
  - Manages column definitions

- **`utils.py`** - Utility functions
  - `standardize_price()` - Convert prices to comma format
  - `standardize_sold()` - Convert sold quantities
  - `extract_domain()` - Extract website from URL
  - `get_source_name()` - Get friendly website name

#### Configuration Files
- **`.env`** - Environment variables
  - `HEADLESS` - Browser visibility (True/False)
  - `TIMEOUT` - Wait timeout in seconds
  - `IMPLICIT_WAIT` - Implicit wait time
  - Website URLs
  - Output settings

- **`requirements.txt`** - Python dependencies
  - selenium>=4.15.2 - Browser automation
  - webdriver-manager>=4.0.1 - Automatic driver management
  - pandas>=2.1.0 - Data processing
  - python-dotenv>=1.0.0 - Environment management

- **`.gitignore`** - Git ignore rules
  - Ignores virtual environment
  - Ignores output files
  - Ignores IDE files
  - Ignores logs

#### Documentation
- **`README.md`** - Complete documentation
  - Features
  - Installation instructions
  - Usage guide
  - Output format
  - Troubleshooting
  - Future improvements

- **`QUICKSTART.md`** - Getting started guide
  - Step-by-step setup
  - Common commands
  - Output format examples
  - Pro tips
  - Troubleshooting shortcuts

- **`INDEX.md`** - This file
  - File organization
  - Module descriptions
  - Usage examples
  - Development guide

### Scrapers Module (`scrapers/`)

#### Base Infrastructure
- **`base_scraper.py`** - Base Selenium wrapper
  - `BaseScraper` class with common methods
  - `_setup_driver()` - Chrome driver configuration
  - `get_page()` - Navigate to URL
  - `wait_for_element()` - Wait for single element
  - `wait_for_elements()` - Wait for multiple elements
  - `scroll_to_element()` - Auto-scroll
  - `scroll_page()` - Page scrolling
  - `get_page_source()` - Get HTML
  - `close()` - Clean shutdown
  - Context manager support

#### Website-Specific Scrapers
- **`bibomart_scraper.py`** - Bibo Mart scraper
  - Extends `BaseScraper`
  - `scrape_products()` - Main scraping method
  - `_extract_product_info()` - Parse product element

- **`avakids_scraper.py`** - AVAKids scraper
  - Handles dynamic Next.js rendered content
  - `scrape_products()` - Main scraping method
  - `_extract_product_info()` - Parse product element

- **`kidsplaza_scraper.py`** - Kids Plaza scraper
  - Handles Kids Plaza format
  - Converts sold format: "(1.500)" → "1,500"
  - `scrape_products()` - Main scraping method
  - `_extract_product_info()` - Parse product element

- **`concung_scraper.py`** - Con Cưng scraper
  - Handles Con Cưng format
  - Converts sold format: "Đã bán 200k+" → "200,000"
  - `scrape_products()` - Main scraping method
  - `_extract_product_info()` - Parse product element

- **`__init__.py`** - Package initialization
  - Exports all scraper classes
  - Enables `from scrapers import ...`

### Directories

- **`venv/`** - Python virtual environment
  - Auto-created by setup.sh
  - Contains all installed packages
  - Source with: `source venv/bin/activate`

- **`output/`** - Output directory
  - Auto-created by main.py
  - Contains CSV files with scraped data
  - Filename format: `products_YYYYMMDD_HHMMSS.csv`

---

## 🔧 Module Details

### config.py

```python
WEBSITES = {
    'bibomart': {...},
    'avakids': {...},
    'kidsplaza': {...},
    'concung': {...}
}

COLUMNS = ['Product Name', 'Selling Price', 'Sold', 'Product URL', 'Source']

HEADLESS = True
TIMEOUT = 10
OUTPUT_FOLDER = './output'
```

### utils.py

#### standardize_price(price_str)
Converts Vietnamese price format to comma-separated:
- Input: `"500.000đ"` → Output: `"500,000"`
- Input: `"1.250.000đ"` → Output: `"1,250,000"`
- Input: `"599,000"` → Output: `"599,000"`

#### standardize_sold(sold_str, format_type=None)
Converts sold quantities to numeric format:
- Con Cưng: `"Đã bán 200k+"` → `"200,000"`
- Kids Plaza: `"(1.500)"` → `"1,500"`
- Plain: `"36"` → `"36"`

### main.py

#### ProductScraperOrchestrator

```python
# Initialize
orchestrator = ProductScraperOrchestrator(headless=True, timeout=10)

# Scrape all websites
orchestrator.scrape_all(num_products_per_site=10)

# Save to CSV
filepath = orchestrator.save_to_csv('output.csv')

# Get DataFrame
df = orchestrator.get_products_dataframe()
```

Command-line arguments:
- `--headless` - Run in headless mode (default: True)
- `--products-per-site` - Products per site (default: 10)
- `--output` - Output filename (default: auto-generated)
- `--timeout` - Timeout in seconds (default: 10)

---

## 🚀 Usage Examples

### Basic Scraping
```bash
cd ~/work/product-scraper
source venv/bin/activate
python main.py
```

### Scrape 20 Products Per Site
```bash
python main.py --products-per-site 20
```

### See Browser in Action
```bash
python main.py --headless False --products-per-site 5
```

### Custom Output
```bash
python main.py --output my_data.csv --products-per-site 15
```

### Long Timeout for Slow Networks
```bash
python main.py --timeout 20 --products-per-site 10
```

### Verify Installation
```bash
python test_setup.py
```

---

## 📊 Data Flow

```
main.py
  ↓
ProductScraperOrchestrator.scrape_all()
  ├── BibomartScraper.scrape_products()
  │   ├── BaseScraper.get_page()
  │   ├── BaseScraper.scroll_page()
  │   └── _extract_product_info()
  │       ├── Find elements
  │       ├── Extract data
  │       └── Standardize prices/sold
  ├── AVAKidsScraper.scrape_products()
  ├── KidsPlazaScraper.scrape_products()
  └── ConCungScraper.scrape_products()
  ↓
utils.standardize_price()
utils.standardize_sold()
  ↓
ProductScraperOrchestrator.save_to_csv()
  ↓
output/products_YYYYMMDD_HHMMSS.csv
```

---

## 🔍 CSS Selectors (for customization)

If websites change their structure, update these selectors in the scraper files:

### Common Selectors to Update
- Product element: `'.product'`, `'.product-item'`, `'[data-product]'`
- Product name: `'h3'`, `'.product-name'`, `'[data-name]'`
- Price: `'.price'`, `'[data-price]'`, `'.product-price'`
- Sold quantity: `'.sold'`, `'.quantity-sold'`, `'[data-sold]'`
- Link: `'a[href]'`

### How to Find New Selectors
1. Run with `--headless False` to see the browser
2. Right-click on element → Inspect
3. Find the CSS class or data attribute
4. Update the selector in the scraper file

---

## 🛠️ Development Guide

### Adding a New Website Scraper

1. Create `scrapers/newsite_scraper.py`:
```python
from .base_scraper import BaseScraper
from utils import standardize_price, standardize_sold

class NewSiteScraper(BaseScraper):
    def __init__(self, headless=True, timeout=10):
        super().__init__(headless, timeout)
        self.source_name = 'New Site'
    
    def scrape_products(self, url, num_products=10):
        self.get_page(url)
        products = []
        # Implement scraping logic
        return products
    
    def _extract_product_info(self, element):
        # Extract name, price, sold, url
        return {
            'Product Name': name,
            'Selling Price': standardize_price(price),
            'Sold': standardize_sold(sold),
            'Product URL': url,
            'Source': self.source_name
        }
```

2. Update `scrapers/__init__.py`:
```python
from .newsite_scraper import NewSiteScraper
__all__ = [..., 'NewSiteScraper']
```

3. Update `config.py`:
```python
WEBSITES['newsite'] = {
    'url': 'https://newsite.com',
    'name': 'New Site',
    ...
}
```

4. Update `main.py` orchestrator:
```python
self.scrapers['newsite'] = NewSiteScraper
```

---

## 📝 CSV Output Format

| Column | Format | Example |
|--------|--------|---------|
| Product Name | Text | Tã quần Huggies Platinum Nature Made size XXL 76 miếng |
| Selling Price | Number with commas | 599,000 |
| Sold | Number with commas | 200,000 |
| Product URL | Full URL | https://www.concung.com/ta-quan-huggies.html |
| Source | Website name | Con Cưng |

---

## 🐛 Debugging Tips

### Enable Verbose Logging
The logger is set to INFO level. For DEBUG:
```python
# In main.py
logging.basicConfig(level=logging.DEBUG)
```

### Test Individual Scraper
```python
from scrapers import ConCungScraper

scraper = ConCungScraper(headless=False)  # See browser
products = scraper.scrape_products('https://www.concung.com', num_products=3)
for p in products:
    print(p)
scraper.close()
```

### Test Data Standardization
```python
from utils import standardize_price, standardize_sold

print(standardize_price('1.250.000đ'))      # Should be '1,250,000'
print(standardize_sold('Đã bán 200k+'))     # Should be '200,000'
print(standardize_sold('(1.500)'))          # Should be '1,500'
```

---

## 📚 References

- [Selenium Documentation](https://www.selenium.dev/documentation/)
- [Pandas Documentation](https://pandas.pydata.org/docs/)
- [Python Logging](https://docs.python.org/3/library/logging.html)

---

## 📄 License & Notes

This project is provided as-is for educational purposes.

---

Generated: June 12, 2026
