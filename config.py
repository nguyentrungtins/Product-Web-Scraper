import os
from dotenv import load_dotenv

load_dotenv()

# Browser settings
HEADLESS = os.getenv('HEADLESS', 'True') == 'True'
TIMEOUT = int(os.getenv('TIMEOUT', '10'))
IMPLICIT_WAIT = int(os.getenv('IMPLICIT_WAIT', '10'))

# Websites configuration
WEBSITES = {
    'bibomart': {
        'url': os.getenv('BIBOMART_URL', 'https://bibomart.com.vn'),
        'name': 'Bibo Mart',
        'category_selector': None,  # Will be identified after inspection
        'product_selector': None,
        'price_format': 'đ',
        'sold_format': None
    },
    'avakids': {
        'url': os.getenv('AVAKIDS_URL', 'https://www.avakids.com'),
        'name': 'AVAKids',
        'category_selector': None,
        'product_selector': None,
        'price_format': 'đ',
        'sold_format': None
    },
    'kidsplaza': {
        'url': os.getenv('KIDSPLAZA_URL', 'https://www.kidsplaza.vn'),
        'name': 'Kids Plaza',
        'category_selector': None,
        'product_selector': None,
        'price_format': 'đ',
        'sold_format': '()'  # (1.500) format
    },
    'concung': {
        'url': os.getenv('CONCUNG_URL', 'https://www.concung.com'),
        'name': 'Con Cưng',
        'category_selector': None,
        'product_selector': None,
        'price_format': 'đ',
        'sold_format': 'Đã bán'  # Đã bán 200k+ format
    }
}

# Output settings
OUTPUT_FORMAT = os.getenv('OUTPUT_FORMAT', 'csv')
OUTPUT_FOLDER = os.getenv('OUTPUT_FOLDER', './output')

# Create output folder if it doesn't exist
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Column names for output
COLUMNS = ['Product Name', 'Selling Price', 'Sold', 'Product URL', 'Source']
