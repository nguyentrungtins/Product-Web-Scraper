# Quick Start Guide - Product Web Scraper

## Setup (One-time only)

### Step 1: Navigate to the project
```bash
cd ~/work/product-scraper
```

### Step 2: Run the setup script
```bash
bash setup.sh
```

This will:
- Create a Python virtual environment
- Install all dependencies
- Create the output directory

### Step 3: Verify everything works
```bash
source venv/bin/activate
python test_setup.py
```

You should see "✓ All tests passed!"

---

## Running the Scraper

### Option 1: Basic usage (10 products per site)
```bash
source venv/bin/activate
python main.py
```

### Option 2: Scrape more products
```bash
source venv/bin/activate
python main.py --products-per-site 20
```

### Option 3: See the browser in action (non-headless mode)
```bash
source venv/bin/activate
python main.py --headless False --products-per-site 5
```

### Option 4: Custom output filename
```bash
source venv/bin/activate
python main.py --output my_products.csv --products-per-site 15
```

---

## What Happens When You Run It

1. **Browser opens** (in headless mode by default - you won't see it)
2. **Website navigation** - visits each e-commerce site
3. **Data extraction** - scrapes product names, prices, sold quantities, URLs
4. **Data standardization** - converts all prices and quantities to consistent format
5. **CSV output** - saves results to `output/products_*.csv`

---

## Output Format

The CSV file contains these columns:

| Column | Example | Notes |
|--------|---------|-------|
| Product Name | Tã quần Huggies Platinum | As displayed on website |
| Selling Price | 599,000 | Comma-separated, no currency |
| Sold | 200,000 | Numeric format with commas |
| Product URL | https://www.concung.com/... | Direct product link |
| Source | Con Cưng | Website name |

---

## Troubleshooting

### Issue: "Module not found" error
**Solution:** Make sure to activate the virtual environment first:
```bash
source venv/bin/activate
```

### Issue: Timeout waiting for elements
**Solution:** Increase the timeout:
```bash
python main.py --timeout 20
```

### Issue: "Chrome not found"
**Solution:** The script will auto-download Chrome driver. If issues persist:
```bash
pip install --upgrade webdriver-manager
```

### Issue: No products scraped
**Solution:** Run in non-headless mode to debug:
```bash
python main.py --headless False --products-per-site 3
```
Watch the browser and check if the website structure has changed.

---

## File Structure

```
~/work/product-scraper/
├── main.py                    # Main scraper script
├── config.py                  # Configuration
├── utils.py                   # Helper functions
├── test_setup.py              # Setup verification
├── setup.sh                   # Automated setup
├── README.md                  # Detailed documentation
├── requirements.txt           # Python dependencies
├── .env                       # Configuration variables
├── venv/                      # Virtual environment (auto-created)
├── output/                    # Generated CSV files
└── scrapers/
    ├── base_scraper.py        # Base class
    ├── bibomart_scraper.py    # Bibo Mart
    ├── avakids_scraper.py     # AVAKids
    ├── kidsplaza_scraper.py   # Kids Plaza
    └── concung_scraper.py     # Con Cưng
```

---

## Pro Tips

### 1. Run multiple times with different settings
```bash
# Get 50 products across all sites
python main.py --products-per-site 50 --timeout 20
```

### 2. Check logs while scraping
Open a new terminal and monitor the output folder:
```bash
watch ls -la output/
```

### 3. Combine multiple runs
```bash
# Run 1: Get products
python main.py --products-per-site 10 --output batch1.csv

# Run 2: Get more products
python main.py --products-per-site 10 --output batch2.csv

# Then combine in Excel or use pandas:
python -c "import pandas as pd; df = pd.concat([pd.read_csv('output/batch1.csv'), pd.read_csv('output/batch2.csv')]); df.to_csv('output/combined.csv', index=False)"
```

### 4. Check the data immediately after scraping
```bash
# View the CSV in terminal
cat output/products_*.csv

# Or use pandas
python -c "import pandas as pd; df = pd.read_csv('output/products_*.csv'); print(df.head(20))"
```

---

## Advanced Configuration

Edit `.env` to customize:

```env
# Browser speed (higher = slower, more stable)
TIMEOUT=10
IMPLICIT_WAIT=10

# Browser visibility
HEADLESS=True          # Set to False to see browser

# Output settings
OUTPUT_FOLDER=./output
```

---

## Next Steps

1. **Run the scraper:** `python main.py`
2. **Check the output:** Look in the `output/` folder for CSV files
3. **Process the data:** Use the CSV in Excel, Python, or your data analysis tool
4. **Schedule runs:** Use cron (Linux/Mac) or Task Scheduler (Windows) to run periodically

---

## Support & Issues

If something goes wrong:

1. **Check the console output** - it shows detailed logs
2. **Run setup test again:** `python test_setup.py`
3. **Try non-headless mode:** `python main.py --headless False`
4. **Increase timeout:** `python main.py --timeout 20`

---

## Important Notes

- ✓ Respects website terms of service
- ⚠ Use responsibly - don't overload servers
- ⚠ Websites may change their HTML structure, requiring selector updates
- ⚠ Some sites may block automated requests - add delays if needed

Happy scraping! 🚀
