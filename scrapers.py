import logging
import random
import time
from typing import Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

"""
scrapers.py

Simple web scraping helpers using requests with retry support.
Includes optional helpers for Selenium (Chrome) for later use.

Dependencies (install as needed):
    pip install requests beautifulsoup4
    pip install selenium webdriver-manager    # for Selenium helpers
"""


# configure basic logging
logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; NASCARScraper/1.0; +https://example.com/bot)"
}

print(requests.get("https://www.lapraptor.com/races/5585/laps/").status_code)