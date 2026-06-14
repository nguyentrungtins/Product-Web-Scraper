# Product Web Scraper

Scrapes product data from Vietnamese e-commerce sites:
- **Bibo Mart** (bibomart.com.vn)
- **AVAKids** (avakids.com)
- **Kids Plaza** (kidsplaza.vn)
- **Con Cưng** (concung.com)

## Two scraping modes

| Mode | Command | Speed | Needs browser |
|------|---------|-------|---------------|
| HTTP async | `python run_http.py` | Fast | No |
| Selenium | `python main.py` | Slow | Chromium |

Prefer HTTP for bulk scraping; use Selenium when sites require JavaScript rendering.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python test_setup.py        # verify install
```

Selenium mode requires Chromium installed at `/usr/bin/chromium` (or `/usr/sbin/chromium`).

## Usage

### HTTP scraper (recommended)

```bash
# Single site
python run_http.py --site concung --max 500

# Single site, higher throughput
python run_http.py --site concung --max 500 --concurrency 30 --rate-limit 0.1

# All sites
python run_http.py --all --max 1000

# Custom output
python run_http.py --site kidsplaza --max 100 --output my_data.csv
```

Options: `--site`, `--all`, `--max` (0 = unlimited), `--concurrency` (default 20), `--rate-limit` (default 0.3s), `--output`.

### Selenium scraper

```bash
python main.py                                 # 10 products per site
python main.py --headless False                 # visible browser for debugging
python main.py --products-per-site 20           # more products
python main.py --timeout 15 --output my.csv
```

Options: `--headless`, `--products-per-site`, `--output`, `--timeout`.

### Bulk scrape all sites (Selenium, unlimited)

```bash
python run_scraper.py
```

## Output

CSV files land in `output/`. Columns:

| Column | Example |
|--------|---------|
| Product Name | Tã quần Huggies Platinum |
| Selling Price | 599,000 |
| Sold | 200,000 |
| Product URL | https://www.concung.com/... |
| Source | Con Cưng |

Filenames: `products_YYYYMMDD_HHMMSS.csv` (Selenium) or `{site}_YYYYMMDD_HHMMSS.csv` (HTTP).

## Data standardization

Prices and sold quantities are normalized by `utils.py`:

```
500.000đ       → 500,000
1.250.000đ     → 1,250,000
Đã bán 200k+   → 200,000
(1.500)        → 1,500
```

Test with: `python utils.py`

## Project structure

```
├── main.py                       # Selenium orchestrator
├── run_http.py                   # HTTP orchestrator (preferred)
├── run_scraper.py                # Bulk Selenium (standalone)
├── config.py                     # Site configs, env loading
├── utils.py                      # Price/sold standardization
├── requirements.txt
├── .env (gitignored)
├── scrapers/
│   ├── base_scraper.py           # Base Selenium class
│   ├── {site}_scraper.py         # Per-site Selenium scrapers
│   └── http/
│       ├── client.py             # AsyncScraperClient, CsvWriter
│       └── {site}.py             # Per-site HTTP scrapers
├── output/                       # CSV output (gitignored)
└── test_setup.py                 # Smoke test
```

## Selector maintenance

All scrapers embed hardcoded CSS selectors, regex patterns, and HTML structure assumptions. When a site redesigns:

- **Selenium**: update selectors in `scrapers/{site}_scraper.py`
- **HTTP**: update JSON-LD / regex / sitemap parsing in `scrapers/http/{site}.py`

Helper scripts for investigating selectors: `quick_inspector.py`, `test_selectors.py`, `direct_test.py`.

## Troubleshooting

**Selenium fails to start**: ensure Chromium is at `/usr/bin/chromium` or `/usr/sbin/chromium`. The scraper does not auto-download drivers.

**No products found**: run with `--headless False` to watch the browser; the site's HTML structure likely changed.

**Timeouts**: increase wait time with `--timeout 20`.

**Module not found**: activate the venv first: `source venv/bin/activate`.
