# AGENTS.md - Product Scraper

## Two scraping architectures

- **Selenium (slow, browser):** `main.py` orchestrator → `scrapers/*_scraper.py` via `BaseScraper`. Uses system Chromium at `/usr/bin/chromium`.
- **HTTP async (fast, no browser):** `run_http.py` orchestrator → `scrapers/http/*.py` via `AsyncScraperClient`. Prefer this for bulk scraping.

## Commands

```bash
# Setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python test_setup.py          # verify install

# Selenium scraping
python main.py                          # 10 products/site
python main.py --headless False         # visible browser for debugging
python main.py --products-per-site 20 --output my.csv

# HTTP scraping (faster, recommended)
python run_http.py --site kidsplaza --max 100
python run_http.py --all --max 1000 --concurrency 30
python run_http.py --site concung --rate-limit 0.5

# Bulk Selenium (unlimited products, standalone script)
python run_scraper.py
```

## Key architecture notes

- Selenium scrapers use system Chromium, **not** webdriver-manager downloads. The `_setup_driver()` method in `base_scraper.py` searches multiple binary paths. If chromium isn't found at the expected paths, scraping fails.
- `utils.py` contains `standardize_price()` and `standardize_sold()` — shared by both Selenium and HTTP scrapers. Test with `python utils.py`.
- CSV encoding differs: Selenium path writes `utf-8`, HTTP `CsvWriter` writes `utf-8-sig` (BOM).
- The `.env` file is in `.gitignore`. Defaults live in `config.py` at the top.
- `run_http.py` injects the project root into `sys.path` at the top — necessary for direct execution without editable install.

## Selectors break when sites change

All scrapers embed hardcoded CSS selectors and HTML structure assumptions. When a site redesigns:
- Selenium scrapers: update selectors in `scrapers/{site}_scraper.py`
- HTTP scrapers: update JSON-LD / regex / sitemap parsing in `scrapers/http/{site}.py`
- Helper scripts for selector investigation: `quick_inspector.py`, `test_selectors.py`, `direct_test.py`

## No build/lint/test pipeline

This project has no build tooling, linter, formatter, typechecker, or CI. The only "tests" are `python test_setup.py` (import/function checks) and ad-hoc scripts (`test_selectors*.py`, `debug_kidsplaza.py`, `test_updated_scrapers.py`).

## Output

- Directory: `output/` (auto-created, gitignored)
- Columns: Product Name, Selling Price, Sold, Product URL, Source
- Default filename: `products_YYYYMMDD_HHMMSS.csv` (Selenium) or `{site}_YYYYMMDD_HHMMSS.csv` (HTTP)
