import re
from typing import Optional


def standardize_price(price_str: str) -> Optional[str]:
    """
    Convert price to standardized format with comma as thousands separator.
    
    Examples:
        '500.000đ' -> '500,000'
        '1.250.000đ' -> '1,250,000'
        '599,000' -> '599,000'
    """
    if not price_str:
        return None
    
    # Remove currency symbol and whitespace
    cleaned = price_str.replace('đ', '').replace('₫', '').strip()
    
    # Remove spaces
    cleaned = cleaned.replace(' ', '')
    
    # Remove all dots (Vietnamese thousands separator) and commas
    # Handle cases: "1.250.000", "1,250,000", "1250000", "1,250.000"
    cleaned = cleaned.replace('.', '').replace(',', '')
    
    # Convert to integer and format with comma separator
    try:
        num = int(cleaned)
        formatted = f"{num:,}"
        return formatted
    except (ValueError, AttributeError):
        return None


def standardize_sold(sold_str: str) -> Optional[str]:
    """
    Convert sold quantity to standardized numeric format.
    
    Handles:
    - Con Cưng format: 'Đã bán 200k+' -> '200,000'
    - Kids Plaza format: '(1.500)' -> '1,500'
    - Plain numbers: '36' -> '36', '1.500' -> '1,500'
    """
    if not sold_str:
        return None
    
    sold_str = sold_str.strip()
    
    # Con Cưng format: "Đã bán 200k+"
    if 'Đã bán' in sold_str:
        # Extract the quantity part
        match = re.search(r'(\d+(?:\.\d+)?)[kK]\+?', sold_str)
        if match:
            num = float(match.group(1))
            # Convert k to thousand
            num = int(num * 1000)
            return f"{num:,}"
    
    # Kids Plaza format: "(1.500)" or "(36)"
    if sold_str.startswith('(') and sold_str.endswith(')'):
        cleaned = sold_str.strip('()')
        # Replace dot with nothing (it's thousands separator in Vietnamese)
        cleaned = cleaned.replace('.', '')
        try:
            num = int(cleaned)
            return f"{num:,}"
        except ValueError:
            return None
    
    # Plain number format
    # Remove parentheses if present
    cleaned = sold_str.strip('()')
    
    # Try to extract number with optional k suffix
    match = re.search(r'(\d+(?:\.\d+)?)[kK]?\+?', cleaned)
    if match:
        num_str = match.group(1)
        # Check if it has 'k' suffix (thousands)
        if 'k' in cleaned.lower():
            num = float(num_str) * 1000
        else:
            # Replace Vietnamese dot separator with nothing
            num_str = num_str.replace('.', '')
            num = float(num_str)
        
        try:
            return f"{int(num):,}"
        except (ValueError, OverflowError):
            return None
    
    return None


def extract_domain(url: str) -> str:
    """Extract domain from URL."""
    if not url:
        return ""
    
    match = re.search(r'(bibomart|avakids|kidsplaza|concung)', url.lower())
    if match:
        return match.group(1)
    return ""


def get_source_name(url: str) -> str:
    """Get friendly source name from URL."""
    sources = {
        'bibomart': 'Bibo Mart',
        'avakids': 'AVAKids',
        'kidsplaza': 'Kids Plaza',
        'concung': 'Con Cưng'
    }
    domain = extract_domain(url)
    return sources.get(domain, 'Unknown')


if __name__ == '__main__':
    # Test functions
    print("Testing price standardization:")
    print(f"  '500.000đ' -> '{standardize_price('500.000đ')}'")
    print(f"  '1.250.000đ' -> '{standardize_price('1.250.000đ')}'")
    print(f"  '599,000' -> '{standardize_price('599,000')}'")
    
    print("\nTesting sold standardization:")
    print(f"  'Đã bán 200k+' -> '{standardize_sold('Đã bán 200k+')}'")
    print(f"  'Đã bán 5k+' -> '{standardize_sold('Đã bán 5k+')}'")
    print(f"  '(36)' -> '{standardize_sold('(36)')}'")
    print(f"  '(1.500)' -> '{standardize_sold('(1.500)')}'")
