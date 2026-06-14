from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from typing import List, Dict, Optional
import time
import logging
import os
import subprocess

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseScraper:
    """Base scraper class with common functionality."""
    
    def __init__(self, headless: bool = True, timeout: int = 10, implicit_wait: int = 10):
        """
        Initialize the scraper with Selenium WebDriver.
        
        Args:
            headless: Run browser in headless mode
            timeout: Explicit wait timeout in seconds
            implicit_wait: Implicit wait timeout in seconds
        """
        self.timeout = timeout
        self.implicit_wait = implicit_wait
        self.driver = self._setup_driver(headless)
    
    def _get_chromedriver_path(self):
        """Find chromedriver in system or return None to use system chromium."""
        paths = [
            '/usr/bin/chromedriver',
            '/usr/local/bin/chromedriver',
            '/snap/bin/chromium',
        ]
        for path in paths:
            if os.path.exists(path):
                return path
        return None
    
    def _setup_driver(self, headless: bool):
        """Setup Chrome WebDriver using system chromium."""
        options = Options()
        
        if headless:
            options.add_argument('--headless=new')
        
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--disable-images')
        options.add_argument('--blink-settings=imagesEnabled=false')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        # Set binary location to system chromium
        chromium_paths = [
            '/usr/sbin/chromium',
            '/usr/bin/chromium',
            '/usr/bin/google-chrome',
            '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
        ]
        
        for path in chromium_paths:
            if os.path.exists(path):
                options.binary_location = path
                logger.info(f"Using Chromium at: {path}")
                break
        
        # Try to create driver without chromedriver service
        try:
            driver = webdriver.Chrome(options=options)
            logger.info("✓ WebDriver initialized successfully")
        except Exception as e:
            logger.error(f"Failed to create WebDriver: {e}")
            raise
        
        driver.implicitly_wait(self.implicit_wait)
        return driver
    
    def get_page(self, url: str):
        """Navigate to a URL and wait for page to load."""
        logger.info(f"Navigating to {url}")
        self.driver.get(url)
        time.sleep(3)
    
    def wait_for_element(self, by: By, value: str, timeout: Optional[int] = None) -> Optional:
        """Wait for an element to be present in the DOM."""
        wait_time = timeout or self.timeout
        try:
            element = WebDriverWait(self.driver, wait_time).until(
                EC.presence_of_element_located((by, value))
            )
            return element
        except Exception as e:
            logger.warning(f"Failed to find element {value}: {e}")
            return None
    
    def wait_for_elements(self, by: By, value: str, timeout: Optional[int] = None) -> List:
        """Wait for elements to be present in the DOM."""
        wait_time = timeout or self.timeout
        try:
            elements = WebDriverWait(self.driver, wait_time).until(
                EC.presence_of_all_elements_located((by, value))
            )
            return elements
        except Exception as e:
            logger.warning(f"Failed to find elements {value}: {e}")
            return []
    
    def scroll_to_element(self, element):
        """Scroll to element."""
        self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
        time.sleep(0.5)
    
    def scroll_page(self, pause_time: float = 1.0):
        """Scroll page to load more content."""
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(pause_time)
    
    def get_page_source(self) -> str:
        """Get the current page source."""
        return self.driver.page_source
    
    def close(self):
        """Close the browser."""
        if self.driver:
            self.driver.quit()
            logger.info("Browser closed")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
