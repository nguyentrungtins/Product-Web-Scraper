#!/usr/bin/env python3
"""
Test script to verify scraper setup and functionality.
Run this before running main scraper to check if everything is configured correctly.
"""

import sys
from pathlib import Path

def test_imports():
    """Test if all required modules can be imported."""
    print("Testing imports...")
    try:
        import selenium
        print("  ✓ selenium")
        import pandas
        print("  ✓ pandas")
        import webdriver_manager
        print("  ✓ webdriver_manager")
        import dotenv
        print("  ✓ python-dotenv")
        return True
    except ImportError as e:
        print(f"  ✗ Missing module: {e}")
        return False


def test_config():
    """Test if configuration can be loaded."""
    print("\nTesting configuration...")
    try:
        from config import WEBSITES, COLUMNS, OUTPUT_FOLDER
        print(f"  ✓ Configuration loaded")
        print(f"    - Websites: {len(WEBSITES)}")
        print(f"    - Output columns: {len(COLUMNS)}")
        print(f"    - Output folder: {OUTPUT_FOLDER}")
        return True
    except Exception as e:
        print(f"  ✗ Configuration error: {e}")
        return False


def test_utils():
    """Test utility functions."""
    print("\nTesting utility functions...")
    try:
        from utils import standardize_price, standardize_sold
        
        # Test price standardization
        price_tests = [
            ('500.000đ', '500,000'),
            ('1.250.000đ', '1,250,000'),
            ('599,000', '599,000'),
        ]
        
        for input_val, expected in price_tests:
            result = standardize_price(input_val)
            if result == expected:
                print(f"  ✓ Price: '{input_val}' → '{result}'")
            else:
                print(f"  ✗ Price: '{input_val}' → '{result}' (expected '{expected}')")
                return False
        
        # Test sold standardization
        sold_tests = [
            ('Đã bán 200k+', '200,000'),
            ('Đã bán 5k+', '5,000'),
            ('(36)', '36'),
            ('(1.500)', '1,500'),
        ]
        
        for input_val, expected in sold_tests:
            result = standardize_sold(input_val)
            if result == expected:
                print(f"  ✓ Sold: '{input_val}' → '{result}'")
            else:
                print(f"  ✗ Sold: '{input_val}' → '{result}' (expected '{expected}')")
                return False
        
        return True
    except Exception as e:
        print(f"  ✗ Utils error: {e}")
        return False


def test_scrapers():
    """Test if scraper classes can be imported."""
    print("\nTesting scraper classes...")
    try:
        from scrapers import BibomartScraper, AVAKidsScraper, KidsPlazaScraper, ConCungScraper
        print("  ✓ BibomartScraper")
        print("  ✓ AVAKidsScraper")
        print("  ✓ KidsPlazaScraper")
        print("  ✓ ConCungScraper")
        return True
    except Exception as e:
        print(f"  ✗ Scraper import error: {e}")
        return False


def test_directories():
    """Test if required directories exist."""
    print("\nTesting directories...")
    try:
        from config import OUTPUT_FOLDER
        output_path = Path(OUTPUT_FOLDER)
        output_path.mkdir(parents=True, exist_ok=True)
        print(f"  ✓ Output directory: {output_path.absolute()}")
        return True
    except Exception as e:
        print(f"  ✗ Directory error: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("SCRAPER SETUP TEST")
    print("=" * 60)
    
    tests = [
        ("Imports", test_imports),
        ("Configuration", test_config),
        ("Utility Functions", test_utils),
        ("Scraper Classes", test_scrapers),
        ("Directories", test_directories),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n✗ {test_name} failed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    all_passed = True
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:8} - {test_name}")
        if not result:
            all_passed = False
    
    print("=" * 60)
    
    if all_passed:
        print("\n✓ All tests passed! You're ready to scrape.")
        print("\nRun the scraper with:")
        print("  python main.py")
        return 0
    else:
        print("\n✗ Some tests failed. Please check the errors above.")
        print("\nTroubleshooting:")
        print("  1. Make sure all requirements are installed:")
        print("     pip install -r requirements.txt")
        print("  2. Check your Python version (3.8+ required)")
        print("  3. Ensure Chrome/Chromium is installed")
        return 1


if __name__ == '__main__':
    sys.exit(main())
