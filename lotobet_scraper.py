#!/usr/bin/env python3
"""
LotoBet Systems Web Scraper

This unified script performs comprehensive web scraping of the LotoBet Systems web application
with enhanced features for intelligent automation:

ENHANCED FEATURES:
- Smart date field handling (single date = today, ranges = yesterday-today)
- Automatic "Ver" button detection and clicking  
- Multi-page pagination support
- CSV/Excel export detection and downloading
- Robust error handling and comprehensive logging

CORE FUNCTIONALITY:
- Automated login authentication
- Report discovery and navigation
- Complete data extraction (tables, text, metadata)
- Multiple output formats (JSON, CSV)
- Cross-platform browser automation (Chrome/Selenium)
"""

import os
import time
import json
import logging
import urllib.parse
import csv
import io
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementClickInterceptedException
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager
from dotenv import load_dotenv
from urllib.parse import urljoin
import pandas as pd

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('lotobet_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class ScraperConfig:
    """Configuration settings for the scraper."""
    base_url: str = "https://bamerican.lotobet.net"
    login_url: str = "https://bamerican.lotobet.net/Acceso.aspx"
    reports_url: str = "https://bamerican.lotobet.net/MisReportes.aspx"
    username: str = ""
    password: str = ""
    headless: bool = False
    wait_timeout: int = 30
    retry_attempts: int = 3
    retry_delay: float = 2.0
    
    @classmethod
    def from_env(cls) -> 'ScraperConfig':
        """Load configuration from environment variables."""
        return cls(
            username=os.getenv('LOTOBET_USERNAME', ''),
            password=os.getenv('LOTOBET_PASSWORD', ''),
            headless=os.getenv('LOTOBET_HEADLESS', 'false').lower() == 'true',
            wait_timeout=int(os.getenv('LOTOBET_TIMEOUT', '30')),
        )

@dataclass
class ReportData:
    """Data structure for extracted report information."""
    report_id: str
    report_name: str
    report_type: str
    generated_date: str
    file_url: str
    csv_files: List[str] = None
    csv_urls: List[str] = None
    file_size: Optional[str] = None
    content: Optional[Dict] = None
    
    def __post_init__(self):
        if self.csv_files is None:
            self.csv_files = []
        if self.csv_urls is None:
            self.csv_urls = []

class LotoBetScraper:
    """Main scraper class for LotoBet Systems."""
    
    def __init__(self, config: ScraperConfig):
        self.config = config
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
        self.is_logged_in = False
        
    def setup_driver(self) -> None:
        """Initialize Chrome WebDriver with appropriate options."""
        chrome_options = Options()
        
        if self.config.headless:
            chrome_options.add_argument('--headless')
            
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        # Optional: Disable images and CSS for faster scraping (commented out for better compatibility)
        # prefs = {
        #     "profile.managed_default_content_settings.images": 2,
        #     "profile.default_content_setting_values.stylesheets": 2
        # }
        # chrome_options.add_experimental_option("prefs", prefs)
        
        # Download preferences for CSV files
        download_prefs = {
            "download.default_directory": os.path.abspath("output"),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        }
        chrome_options.add_experimental_option("prefs", download_prefs)
        
        try:
            # Try multiple ChromeDriver initialization methods for better compatibility
            driver_options = [
                # Method 1: WebDriver Manager with cache clearing
                lambda: webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options),
                
                # Method 2: Auto-detection (ChromeDriver in PATH)
                lambda: webdriver.Chrome(options=chrome_options),
                
                # Method 3: Manual path override for Apple Silicon
                lambda: webdriver.Chrome(service=Service("/opt/homebrew/bin/chromedriver"), options=chrome_options),
                
                # Method 4: Local installation path
                lambda: webdriver.Chrome(service=Service("/usr/local/bin/chromedriver"), options=chrome_options)
            ]
            
            success = False
            for i, driver_init in enumerate(driver_options, 1):
                try:
                    self.driver = driver_init()
                    logger.info(f"WebDriver initialized successfully with method {i}")
                    success = True
                    break
                except Exception as e:
                    logger.warning(f"Method {i} failed: {e}")
                    continue
            
            if not success:
                raise Exception("All ChromeDriver initialization methods failed")
                
            self.wait = WebDriverWait(self.driver, self.config.wait_timeout)
            logger.info("WebDriver setup completed successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize WebDriver: {e}")
            logger.error("Try running: python fix_chromedriver.py to fix ChromeDriver issues")
            raise
            
    def login(self) -> bool:
        """
        Perform login to the LotoBet system.
        
        Returns:
            bool: True if login successful, False otherwise
        """
        if not self.config.username or not self.config.password:
            logger.error("Username and password must be provided")
            return False
            
        try:
            logger.info(f"Attempting to login to {self.config.login_url}")
            self.driver.get(self.config.login_url)
            
            # Wait for login form to load
            logger.info("Waiting for login form to load...")
            time.sleep(2)  # Give page time to load
            
            # Find username and password fields with correct names
            username_selectors = [
                (By.NAME, "txtUser"),        # Primary selector from HTML
                (By.ID, "txtUser"),          # Fallback by ID
                (By.CSS_SELECTOR, "input[name='txtUser']"),
                (By.NAME, "txtUsuario"),     # Original fallback
                (By.XPATH, "//input[@placeholder='User name']")
            ]
            
            password_selectors = [
                (By.NAME, "txtPwd"),         # Primary selector from HTML
                (By.ID, "txtPwd"),           # Fallback by ID
                (By.CSS_SELECTOR, "input[name='txtPwd']"),
                (By.NAME, "txtPassword"),    # Original fallback
                (By.XPATH, "//input[@placeholder='Password']")
            ]
            
            # Find username field
            username_field = None
            for selector_type, selector_value in username_selectors:
                try:
                    username_field = self.driver.find_element(selector_type, selector_value)
                    logger.info(f"Found username field: {selector_type}='{selector_value}'")
                    break
                except NoSuchElementException:
                    continue
            
            if not username_field:
                logger.error("Could not find username field on login page")
                return False
            
            # Find password field
            password_field = None
            for selector_type, selector_value in password_selectors:
                try:
                    password_field = self.driver.find_element(selector_type, selector_value)
                    logger.info(f"Found password field: {selector_type}='{selector_value}'")
                    break
                except NoSuchElementException:
                    continue
            
            if not password_field:
                logger.error("Could not find password field on login page")
                return False
            
            # Clear and enter credentials
            logger.info("Entering credentials...")
            username_field.clear()
            username_field.send_keys(self.config.username)
            time.sleep(0.5)
            
            password_field.clear()
            password_field.send_keys(self.config.password)
            time.sleep(0.5)
            
            # Find and click login button
            login_button_selectors = [
                (By.ID, "icmdLogin"),        # Primary selector from HTML
                (By.NAME, "icmdLogin"),      # Fallback by name
                (By.CSS_SELECTOR, "input[value='Login']"),
                (By.XPATH, "//input[@type='submit' and @value='Login']"),
                (By.XPATH, "//button[contains(text(), 'Login')]")
            ]
            
            login_button = None
            for selector_type, selector_value in login_button_selectors:
                try:
                    login_button = self.driver.find_element(selector_type, selector_value)
                    logger.info(f"Found login button: {selector_type}='{selector_value}'")
                    break
                except NoSuchElementException:
                    continue
            
            if not login_button:
                logger.error("Could not find login button")
                # Try clicking username field to trigger auto-submit if it's the last focused element
                username_field.click()
                username_field.send_keys("\n")  # Try Enter key
                time.sleep(2)
            else:
                login_button.click()
                logger.info("Clicked login button")
            
            # Wait for redirect/response after login
            logger.info("Waiting for login response...")
            time.sleep(5)  # Give more time for response
            
            # Check if login was successful by looking for success indicators
            success_indicators = [
                (By.ID, "menu"),
                (By.CLASS_NAME, "navbar"),
                (By.XPATH, "//a[contains(@href, 'MisReportes.aspx')]")  # Reports link
            ]
            
            login_success = False
            for indicator_type, indicator_value in success_indicators:
                try:
                    self.wait.until(EC.presence_of_element_located((indicator_type, indicator_value)))
                    logger.info(f"Login successful - found success indicator: {indicator_value}")
                    login_success = True
                    break
                except TimeoutException:
                    continue
            
            # Additional check: look at current URL to see if we were redirected
            current_url = self.driver.current_url
            logger.info(f"Current URL after login attempt: {current_url}")
            
            if "Acceso.aspx" not in current_url and login_success:
                self.is_logged_in = True
                logger.info("Login successful")
                return True
            else:
                # Check for error messages on the page
                try:
                    error_elements = [
                        self.driver.find_elements(By.CSS_SELECTOR, "[class*='error']"),
                        self.driver.find_elements(By.CSS_SELECTOR, "[style*='color: red']"),
                        self.driver.find_elements(By.CSS_SELECTOR, ".alert-danger"),
                        self.driver.find_elements(By.XPATH, "//*[contains(text(), 'invalid') or contains(text(), 'error')]")
                    ]
                    
                    errors_found = []
                    for error_list in error_elements:
                        for error_element in error_list:
                            if error_element.is_displayed():
                                error_text = error_element.text.strip()
                                if error_text:
                                    errors_found.append(error_text)
                    
                    if errors_found:
                        logger.error(f"Login failed - errors found: {errors_found}")
                    else:
                        logger.error("Login failed - no success indicators found")
                except Exception as parse_error:
                    logger.error(f"Login failed - unable to parse response: {parse_error}")
                
                return False
                
        except Exception as e:
            logger.error(f"Login error: {e}")
            # Take screenshot for debugging
            try:
                screenshot_path = f"login_error_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                self.driver.save_screenshot(screenshot_path)
                logger.info(f"Screenshot saved: {screenshot_path}")
            except:
                pass
            return False
    
    def navigate_to_reports(self) -> bool:
        """
        Navigate to the Reports section.

        Returns:
            bool: True if navigation successful, False otherwise
        """
        try:
            logger.info("Navigating to Reports section")
            
            # Multiple ways to find the Reports link
            reports_selectors = [
                (By.XPATH, "//a[contains(@href, 'MisReportes.aspx')]"),
                (By.XPATH, "//a[contains(text(), 'Reportes')]"),
                (By.XPATH, "//a[contains(text(), 'Reports')]"),
                (By.CSS_SELECTOR, "a[href*='MisReportes']"),
                (By.CSS_SELECTOR, "a[href*='report']")
            ]
            
            reports_link = None
            for selector_type, selector_value in reports_selectors:
                try:
                    reports_link = self.driver.find_element(selector_type, selector_value)
                    logger.info(f"Found reports link: {selector_type}='{selector_value}'")
                    break
                except NoSuchElementException:
                    continue
            
            if not reports_link:
                logger.error("Reports link not found - trying direct navigation")
                # Try direct navigation as fallback
                reports_url = "https://bamerican.lotobet.net/MisReportes.aspx"
                self.driver.get(reports_url)
                time.sleep(3)
                
                # Check if we reached the reports page
                current_url = self.driver.current_url
                if "MisReportes.aspx" in current_url:
                    logger.info("Direct navigation to reports successful")
                    return True
                else:
                    logger.error("Direct navigation failed")
                    return False
            else:
                reports_link.click()
                logger.info("Clicked reports link")
            
            # Wait for reports page to load
            logger.info("Waiting for reports page to load...")
            time.sleep(3)
            
            # Check if we're on the reports page
            current_url = self.driver.current_url
            logger.info(f"Current URL: {current_url}")
            
            if "MisReportes.aspx" in current_url:
                logger.info("Successfully navigated to Reports section")
                return True
            else:
                logger.warning(f"Reports navigation may have failed - current URL: {current_url}")
                # Check if page loaded successfully anyway
                try:
                    self.wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
                    logger.info("Page loaded successfully, assuming reports navigation worked")
                    return True
                except TimeoutException:
                    logger.error("Page did not load after reports navigation")
                    return False
            
        except NoSuchElementException:
            logger.error("Reports link not found")
            return False
        except TimeoutException:
            logger.error("Timeout waiting for reports page to load")
            return False
        except Exception as e:
            logger.error(f"Error navigating to reports: {e}")
            return False
    
    def get_report_list(self) -> List[Dict[str, Any]]:
        """
        Extract list of available reports from the reports page.
        Only returns the two specific reports we're interested in:
        - Resumen de Ventas por Ruta de Recolección
        - Reporte Detallados de Ventas por Dia
        
        Returns:
            List of report dictionaries containing report information
        """
        reports = []
        
        # Define the specific reports we want to scrape
        target_reports = [
            "Resumen de Ventas por Ruta de Recolección",
            "Reporte Detallados de Ventas por Dia"
        ]
        
        try:
            # Wait for reports table/container to load
            time.sleep(2)
            
            # Look for report elements based on actual HTML structure
            report_links = self.driver.find_elements(
                By.XPATH, "//a[contains(@href, 'ReportesVisor.aspx')]"
            )
            
            if report_links:
                logger.info(f"Found {len(report_links)} report links, filtering for target reports")
                
                # Extract report information from each link
                for i, link in enumerate(report_links):
                    try:
                        report_name = link.text.strip()
                        
                        # Only process reports that match our target list
                        if report_name not in target_reports:
                            logger.info(f"Skipping report: {report_name}")
                            continue
                        
                        report_info = {
                            'name': report_name,
                            'url': link.get_attribute('href'),
                            'clickable': link.is_displayed() and link.is_enabled(),
                            'element_index': i
                        }
                        
                        # Extract report ID from URL if present
                        url = report_info['url']
                        if 'id=' in url:
                            try:
                                import urllib.parse
                                parsed_url = urllib.parse.urlparse(url)
                                parsed_params = urllib.parse.parse_qs(parsed_url.query)
                                if 'id' in parsed_params:
                                    report_info['report_id'] = parsed_params['id'][0]
                                if 'o' in parsed_params:
                                    report_info['report_option'] = parsed_params['o'][0]
                            except Exception:
                                pass
                        
                        reports.append(report_info)
                        logger.info(f"Added target report: {report_info['name']}")
                            
                    except Exception as e:
                        logger.warning(f"Failed to extract info from report link {i}: {e}")
                        continue
            
            if not report_links:
                logger.warning("No report links found - trying alternative selectors")
                
                # Try alternative selectors
                alternative_selectors = [
                    "//table[@class='table']//a",
                    "//td//a",
                    "//a[contains(@href, 'reporte')]",  # Spanish version
                    "//div[@id='content_div']//a"
                ]
                
                for selector in alternative_selectors:
                    try:
                        elements = self.driver.find_elements(By.XPATH, selector)
                        if elements:
                            logger.info(f"Found {len(elements)} elements with alternative selector: {selector}")
                            for element in elements:
                                href = element.get_attribute('href')
                                if href and ('reporte' in href.lower() or 'reportesvisor' in href.lower()):
                                    report_name = element.text.strip()
                                    
                                    # Only process reports that match our target list
                                    if report_name not in target_reports:
                                        logger.info(f"Skipping report (alternative): {report_name}")
                                        continue
                                    
                                    report_info = {
                                        'name': report_name,
                                        'url': href,
                                        'clickable': element.is_displayed() and element.is_enabled()
                                    }
                                    if report_info['name']:
                                        reports.append(report_info)
                                        logger.info(f"Added target report (alternative): {report_info['name']}")
                            break
                    except Exception:
                        continue
            
            # If still no reports found, save page source for analysis
            if not reports:
                logger.warning("No target reports found - saving page source for analysis")
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"reports_page_source_{timestamp}.html"
                try:
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(self.driver.page_source)
                    logger.info(f"Page source saved to: {filename}")
                except Exception as save_error:
                    logger.error(f"Failed to save page source: {save_error}")
            
            logger.info(f"Found {len(reports)} target reports: {[r['name'] for r in reports]}")
            return reports
            
        except Exception as e:
            logger.error(f"Error getting report list: {e}")
            return []
    
    def _extract_report_info(self, element, selector: str) -> Optional[Dict[str, Any]]:
        """Extract report information from a single page element."""
        try:
            report_info = {
                'name': '',
                'type': '',
                'date': '',
                'url': '',
                'element_html': element.get_attribute('outerHTML')[:200]  # First 200 chars for debugging
            }
            
            # Try to extract common attributes
            try:
                report_info['name'] = element.text.strip() or element.get_attribute('title') or ''
            except:
                report_info['name'] = 'Unknown'
            
            try:
                href = element.get_attribute('href')
                if href:
                    report_info['url'] = href if href.startswith('http') else f"{self.config.base_url}/{href}"
            except:
                pass
            
            return report_info
            
        except Exception as e:
            logger.warning(f"Error extracting report info: {e}")
            return None
    
    def scrape_report_data(self, report_info: Dict[str, Any]) -> Optional[ReportData]:
        """
        Scrape data from a specific report.
        
        Args:
            report_info: Dictionary containing report information
            
        Returns:
            ReportData object with scraped data, or None if failed
        """
        try:
            report_url = report_info.get('url')
            if not report_url:
                logger.warning(f"No URL found for report: {report_info.get('name', 'Unknown')}")
                return None
            
            logger.info(f"Scraping report: {report_info.get('name', 'Unknown')}")
            
            # Navigate to report URL
            self.driver.get(report_url)
            
            # Wait for report page to load
            self.wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            time.sleep(2)
            
            # Extract report data based on common structures
            report_data = ReportData(
                report_id=self._generate_report_id(report_info),
                report_name=report_info.get('name', 'Unknown'),
                report_type=self._extract_report_type(),
                generated_date=datetime.now().isoformat(),
                file_url=report_url,
                content=self._extract_report_content()
            )
            
            logger.info(f"Successfully scraped report: {report_data.report_name}")
            return report_data
            
        except Exception as e:
            logger.error(f"Error scraping report {report_info.get('name', 'Unknown')}: {e}")
            return None
    
    def handle_date_fields(self, report_name: str) -> bool:
        """Handle date input fields on report pages."""
        logger.info(f"Checking for date fields on report: {report_name}")
        
        try:
            # Find date input fields
            date_selectors = [
                "input[type='date']",
                "input[name*='date']", 
                "input[id*='date']",
                "input[class*='date']",
                "input[placeholder*='date']",
                ".datepicker",
                ".hasDatepicker"
            ]
            
            date_fields = []
            for selector in date_selectors:
                try:
                    fields = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    date_fields.extend(fields)
                except Exception:
                    continue
            
            # Also look for specific date input patterns, including Fecha Desde/Hasta
            xpath_selectors = [
                "//input[contains(@name, 'desde') or contains(@id, 'desde')]",
                "//input[contains(@name, 'hasta') or contains(@id, 'hasta')]",
                "//input[contains(@name, 'Desde') or contains(@id, 'Desde')]",
                "//input[contains(@name, 'Hasta') or contains(@id, 'Hasta')]",
                "//input[contains(@name, 'fecha')]",
                "//input[contains(@name, 'Fecha')]", 
                "//input[contains(@id, 'fecha')]",
                "//input[contains(@id, 'Fecha')]",
                "//input[@type='text' and contains(@placeholder, 'date')]"
            ]
            
            for xpath in xpath_selectors:
                try:
                    fields = self.driver.find_elements(By.XPATH, xpath)
                    date_fields.extend(fields)
                except Exception:
                    continue
            
            if not date_fields:
                logger.info("No date fields found")
                return True
            
            logger.info(f"Found {len(date_fields)} date fields")
            
            # Use specific date range: 05-10-2025 to 05-10-2025 (DD-MM-YYYY format)
            target_date = "05-10-2025"
            target_date_alt = "05/10/2025"  # Alternative format
            
            # Determine if single date or date range
            text_content = self.driver.find_element(By.TAG_NAME, "body").text.lower()
            has_range = any(keyword in text_content for keyword in [
                'desde', 'hasta', 'from', 'to', 'between', 'entre'
            ])
            
            if has_range and len(date_fields) >= 2:
                logger.info(f"Setting date range: {target_date} to {target_date}")
                # Set both fields to the same date (2025-10-05)
                try:
                    self._set_date_field(date_fields[0], target_date, target_date_alt)
                    time.sleep(1)
                    self._set_date_field(date_fields[1], target_date, target_date_alt)
                    logger.info("Date range set successfully")
                except Exception as e:
                    logger.error(f"Failed to set date range: {e}")
            else:
                logger.info(f"Setting single date: {target_date}")
                # Set single date field to 2025-10-05
                try:
                    self._set_date_field(date_fields[0], target_date, target_date_alt)
                    logger.info("Single date set successfully")
                except Exception as e:
                    logger.error(f"Failed to set single date: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error handling date fields: {e}")
            return False
    
    def _set_date_field(self, field, primary_format: str, secondary_format: str) -> None:
        """Set date value in a field with multiple format attempts."""
        try:
            field.clear()
            field.send_keys(primary_format)
            time.sleep(0.5)
        except Exception:
            try:
                # Try alternative format
                field.clear()
                field.send_keys(secondary_format)
                time.sleep(0.5)
            except Exception:
                # Try JavaScript approach
                self.driver.execute_script("arguments[0].value = arguments[1];", field, primary_format)
                field.send_keys(Keys.TAB)  # Trigger change event
                time.sleep(0.5)
    
    def find_and_click_view_button(self) -> bool:
        """Find and click the 'View' button ('Ver' in Spanish)."""
        logger.info("Looking for view button...")
        
        view_button_selectors = [
            # Spanish
            "//input[@value='Ver']",
            "//button[contains(text(), 'Ver')]",
            "//input[@value='Vista']",
            "//a[contains(text(), 'Ver')]",
            "//button[contains(text(), 'Vista')]",
            
            # English
            "//input[@value='View']",
            "//button[contains(text(), 'View')]",
            "//input[@value='Show']",
            "//button[contains(text(), 'Show')]",
            
            # Generic patterns
            "//input[@type='submit' and (@value='Ver' or @value='View' or @value='Generar' or @value='Generate')]",
            "//button[@type='submit']",
            "//input[@type='button' and contains(@value, 'ver')]",
            "//input[@type='button' and contains(@value, 'Ver')]"
        ]
        
        for selector in view_button_selectors:
            try:
                buttons = self.driver.find_elements(By.XPATH, selector)
                
                for button in buttons:
                    if button.is_displayed() and button.is_enabled():
                        button_text = button.get_attribute('value') or button.text or ""
                        logger.info(f"Found view button: {button_text}")
                        
                        # Try to click
                        try:
                            button.click()
                            logger.info("Successfully clicked view button")
                            time.sleep(3)  # Wait for data to load
                            return True
                        except ElementClickInterceptedException:
                            # Try clicking "Ver" view first
                            self.driver.execute_script("arguments[0].scrollIntoView(true);", button)
                            time.sleep(1)
                            button.click()
                            logger.info("Successfully clicked view button (with scroll)")
                            time.sleep(3)
                            return True
                        except Exception as e:
                            logger.warning(f"Failed to click button {button_text}: {e}")
                            continue
                            
            except Exception:
                continue
        
        logger.info("No view button found")
        return False
    
    def handle_pagination(self, report_data: ReportData) -> List[str]:
        """Handle pagination and extract all pages of data."""
        logger.info("Checking for pagination...")
        all_data = []
        page_urls = []
        
        try:
            # Look for pagination controls
            pagination_selectors = [
                "//a[contains(@href, 'page') or contains(@href, 'Page')]",
                "//a[text()='>>' or text()='>']",
                "//a[contains(text(), 'Siguiente') or contains(text(), 'Next')]",
                "//input[@value='Siguiente' or @value='Next']",
                ".pagination a",
                ".pager a"
            ]
            
            current_page = 1
            max_pages = 50  # Safety limit
            
            while current_page <= max_pages:
                # Extract data from current page
                logger.info(f"Extracting data from page {current_page}")
                page_data = self._extract_page_data()
                if page_data:
                    all_data.append(page_data)
                
                current_url = self.driver.current_url
                page_urls.append(current_url)
                
                # Look for next page link
                next_button = None
                for selector in pagination_selectors:
                    try:
                        next_buttons = self.driver.find_elements(By.XPATH, selector)
                        for btn in next_buttons:
                            if btn.is_displayed() and btn.is_enabled():
                                btn_text = btn.text.strip() or btn.get_attribute('value') or ""
                                if any(keyword in btn_text for keyword in ['>', '>>', 'Next', 'Siguiente']):
                                    next_button = btn
                                    break
                        if next_button:
                            break
                    except Exception:
                        continue
                
                if not next_button:
                    logger.info(f"No more pages found. Total pages: {current_page}")
                    break
                
                # Click next page
                try:
                    next_button.click()
                    time.sleep(3)
                    current_page += 1
                    
                    # Check if URL changed
                    new_url = self.driver.current_url
                    if new_url == current_url:
                        logger.info("Next page click didn't change URL, stopping pagination")
                        break
                        
                except Exception as e:
                    logger.error(f"Failed to click next page: {e}")
                    break
            
            # Update report data with pagination info
            report_data.content = {
                'total_pages': len(all_data),
                'page_data': all_data,
                'pagination_urls': page_urls
            }
            
            return page_urls
            
        except Exception as e:
            logger.error(f"Error handling pagination: {e}")
            return page_urls
    
    def _extract_page_data(self) -> Dict[str, Any]:
        """Extract data from the current page."""
        page_data = {
            'text_content': '',
            'tables': [],
            'url': self.driver.current_url,
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            # Extract text content
            page_data['text_content'] = self.driver.find_element(By.TAG_NAME, "body").text
            
            # Extract tables
            tables = self.driver.find_elements(By.TAG_NAME, "table")
            for table in tables:
                try:
                    table_data = self._extract_table_data(table)
                    page_data['tables'].append(table_data)
                except Exception as e:
                    logger.warning(f"Failed to extract table data: {e}")
            
        except Exception as e:
            logger.warning(f"Error extracting page data: {e}")
        
        return page_data
    
    def search_for_export_button(self) -> Optional[str]:
        """Search for the LotoBet CSV export button and click it to download CSV."""
        logger.info("Looking for LotoBet CSV export button...")
        
        # First, click the export dropdown menu button
        export_dropdown_clicked = self._click_export_dropdown()
        if not export_dropdown_clicked:
            logger.warning("Could not click export dropdown menu")
            return None
        
        # Wait for dropdown to appear
        time.sleep(2)
        
        # Now look for the CSV export option in the dropdown
        csv_export_clicked = self._click_csv_export_option()
        if csv_export_clicked:
            return "csv_downloaded"
        
        logger.info("No LotoBet CSV export button found")
        return None
    
    def _click_export_dropdown(self) -> bool:
        """Click the export dropdown menu button."""
        logger.info("Looking for export dropdown menu button...")
        
        # Look for the export dropdown button
        export_dropdown_selectors = [
            "//div[@id='ctl00_ContentPlaceHolder1_rptViewer_ctl09_ctl04_ctl00']",
            "//div[contains(@id, 'ctl00_ContentPlaceHolder1_rptViewer') and contains(@class, 'HoverButton')]",
            "//div[@class='HoverButton' and contains(.//span, 'glyphui-save')]",
            "//table[@title='Export drop down menu']",
            "//a[@title='Export drop down menu']",
            "//span[@class='glyphui glyphui-save']/parent::a",
            "//*[contains(@title, 'Export drop down menu')]"
        ]
        
        for selector in export_dropdown_selectors:
            try:
                elements = self.driver.find_elements(By.XPATH, selector)
                logger.info(f"Export dropdown selector '{selector}' found {len(elements)} elements")
                
                for element in elements:
                    if element.is_displayed() and element.is_enabled():
                        element_text = element.text or element.get_attribute('title') or ""
                        logger.info(f"Found export dropdown button: {element_text}")
                        
                        # Click the export dropdown button
                        try:
                            # Scroll element into view if needed
                            self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
                            time.sleep(0.5)
                            
                            element.click()
                            logger.info("Successfully clicked export dropdown button")
                            return True
                            
                        except ElementClickInterceptedException:
                            # Try JavaScript click if regular click fails
                            try:
                                self.driver.execute_script("arguments[0].click();", element)
                                logger.info("Successfully clicked export dropdown button (JavaScript)")
                                return True
                            except Exception as js_e:
                                logger.warning(f"JavaScript click also failed: {js_e}")
                                continue
                        except Exception as e:
                            logger.warning(f"Failed to click export dropdown button: {e}")
                            continue
                    else:
                        logger.info(f"Export dropdown element found but not displayed/enabled: {element.text[:30] if element.text else 'No text'}")
                        
            except Exception as e:
                logger.debug(f"Export dropdown selector {selector} failed: {e}")
                continue
        
        logger.warning("No export dropdown button found")
        return False
    
    def _click_csv_export_option(self) -> bool:
        """Click the CSV export option from the dropdown menu."""
        logger.info("Looking for CSV export option in dropdown...")
        
        # Look for the CSV export option
        csv_export_selectors = [
            "//a[@class='ActiveLink' and contains(text(), 'CSV (comma delimited)')]",
            "//a[contains(@onclick, 'exportReport') and contains(@onclick, 'CSV')]",
            "//a[contains(@title, 'CSV (comma delimited)')]",
            "//a[contains(@onclick, 'ctl00_ContentPlaceHolder1_rptViewer') and contains(@onclick, 'CSV')]",
            "//a[contains(@onclick, 'exportReport')]",
            "//a[@class='ActiveLink' and contains(@onclick, 'CSV')]",
            "//a[contains(text(), 'CSV')]",
            "//*[contains(@onclick, 'exportReport')]"
        ]
        
        for selector in csv_export_selectors:
            try:
                elements = self.driver.find_elements(By.XPATH, selector)
                logger.info(f"CSV export selector '{selector}' found {len(elements)} elements")
                
                for element in elements:
                    if element.is_displayed() and element.is_enabled():
                        element_text = element.text or element.get_attribute('title') or ""
                        element_onclick = element.get_attribute('onclick') or ""
                        
                        logger.info(f"Found CSV export option: {element_text}")
                        logger.info(f"Button onclick: {element_onclick}")
                        
                        # Click the CSV export button
                        try:
                            # Scroll element into view if needed
                            self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
                            time.sleep(0.5)
                            
                            element.click()
                            logger.info("Successfully clicked CSV export option")
                            time.sleep(2)  # Wait for download to start
                            
                            return True
                            
                        except ElementClickInterceptedException:
                            # Try JavaScript click if regular click fails
                            try:
                                self.driver.execute_script("arguments[0].click();", element)
                                logger.info("Successfully clicked CSV export option (JavaScript)")
                                time.sleep(2)
                                return True
                            except Exception as js_e:
                                logger.warning(f"JavaScript click also failed: {js_e}")
                                continue
                        except Exception as e:
                            logger.warning(f"Failed to click CSV export option: {e}")
                            continue
                    else:
                        logger.info(f"CSV export element found but not displayed/enabled: {element.text[:30] if element.text else 'No text'}")
                        
            except Exception as e:
                logger.debug(f"CSV export selector {selector} failed: {e}")
                continue
        
        logger.warning("No CSV export option found in dropdown")
        return False
    
    def download_csv_from_url(self, url: str, filename_prefix: str) -> Optional[str]:
        """Download CSV from URL."""
        try:
            response = requests.get(url, cookies=self.driver.get_cookies())
            response.raise_for_status()
            
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{filename_prefix}_{timestamp}.csv"
            filepath = os.path.join("output", filename)
            
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"CSV downloaded: {filename}")
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to download CSV from URL {url}: {e}")
            return None
    
    def wait_for_csv_download(self, timeout: int = 30) -> Optional[str]:
        """Wait for CSV file to be downloaded and return the file path."""
        logger.info("Waiting for CSV download to complete...")
        
        download_dir = os.path.abspath("output")
        if not os.path.exists(download_dir):
            os.makedirs(download_dir, exist_ok=True)
        
        start_time = time.time()
        initial_files = set(os.listdir(download_dir)) if os.path.exists(download_dir) else set()
        
        while time.time() - start_time < timeout:
            try:
                current_files = set(os.listdir(download_dir)) if os.path.exists(download_dir) else set()
                new_files = current_files - initial_files
                
                for filename in new_files:
                    if filename.endswith('.csv'):
                        filepath = os.path.join(download_dir, filename)
                        # Check if file is still being written (size is stable)
                        time.sleep(1)
                        if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
                            logger.info(f"CSV download completed: {filename}")
                            return filepath
                
                time.sleep(1)
                
            except Exception as e:
                logger.warning(f"Error checking for downloaded files: {e}")
                time.sleep(1)
        
        logger.warning("CSV download timeout - no new CSV file found")
        return None
    
    def scrape_report_with_enhancements(self, report_info: Dict[str, Any]) -> Optional[ReportData]:
        """Enhanced report scraping with all new features."""
        try:
            report_url = report_info.get('url')
            report_name = report_info.get('name', 'Unknown')
            
            if not report_url:
                logger.warning(f"No URL found for report: {report_name}")
                return None
            
            logger.info(f"Processing enhanced report: {report_name}")
            
            # Navigate to report URL
            self.driver.get(report_url)
            self.wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            time.sleep(2)
            
            # Step 1: Handle date fields
            self.handle_date_fields(report_name)
            
            # Step 2: Click view button
            view_clicked = self.find_and_click_view_button()
            
            # Step 3: Look for export button and download CSV
            export_result = self.search_for_export_button()
            
            # Step 4: Handle pagination
            report_data = ReportData(
                report_id=self._generate_report_id(report_info),
                report_name=report_name,
                report_type=self._extract_report_type(),
                generated_date=datetime.now().isoformat(),
                file_url=report_url
            )
            
            # Handle pagination
            self.handle_pagination(report_data)
            
            # Process CSV download results
            csv_files = []
            csv_urls = []
            
            if export_result:
                if export_result == "csv_downloaded":
                    # CSV export button was clicked, wait for download
                    csv_filename = self.wait_for_csv_download()
                    if csv_filename:
                        csv_files.append(csv_filename)
                        csv_urls.append("export_button_clicked")
                elif export_result.startswith("http"):
                    # Direct URL download
                    csv_filename = self.download_csv_from_url(export_result, report_name.replace(' ', '_'))
                    if csv_filename:
                        csv_files.append(csv_filename)
                        csv_urls.append(export_result)
                elif os.path.exists(export_result):
                    # Direct file path
                    csv_files.append(export_result)
                    csv_urls.append("direct_download")
            
            report_data.csv_files = csv_files
            report_data.csv_urls = csv_urls
            
            logger.info(f"Successfully processed enhanced report: {report_name}")
            return report_data
            
        except Exception as e:
            logger.error(f"Error processing enhanced report {report_info.get('name', 'Unknown')}: {e}")
            return None
    
    def _generate_report_id(self, report_info: Dict[str, Any]) -> str:
        """Generate a unique ID for the report."""
        name = report_info.get('name', 'unknown')
        url = report_info.get('url', '')
        return f"{name}_{hash(url) % 10000}"
    
    def _extract_report_type(self) -> str:
        """Extract report type from the current page."""
        try:
            # Look for common indicators of report type
            page_title = self.driver.title
            url = self.driver.current_url
            
            if 'sales' in url.lower() or 'ventas' in url.lower():
                return 'Sales Report'
            elif 'lottery' in url.lower() or 'loteria' in url.lower():
                return 'Lottery Report'
            elif 'payments' in url.lower() or 'pagos' in url.lower():
                return 'Payments Report'
            else:
                return 'General Report'
                
        except Exception:
            return 'Unknown Report'
    
    def _extract_report_content(self) -> Dict[str, Any]:
        """Extract structured data from the current report page."""
        content = {
            'text_content': '',
            'tables': [],
            'charts': [],
            'metadata': {}
        }
        
        try:
            # Extract text content
            content['text_content'] = self.driver.find_element(By.TAG_NAME, "body").text
            
            # Extract tables if present
            tables = self.driver.find_elements(By.TAG_NAME, "table")
            for table in tables:
                try:
                    table_data = self._extract_table_data(table)
                    content['tables'].append(table_data)
                except Exception as e:
                    logger.warning(f"Failed to extract table data: {e}")
            
            # Extract metadata
            content['metadata'] = {
                'page_title': self.driver.title,
                'url': self.driver.current_url,
                'scraped_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.warning(f"Error extracting report content: {e}")
        
        return content
    
    def _extract_table_data(self, table_element) -> Dict[str, Any]:
        """Extract data from a table element."""
        try:
            # Extract table headers
            headers = []
            header_elements = table_element.find_elements(By.TAG_NAME, "th")
            if not header_elements:
                header_elements = table_element.find_elements(
                    By.XPATH, ".//tr[1]/td"  # Use first row if no th elements
                )
            
            for header in header_elements:
                headers.append(header.text.strip())
            
            # Extract table rows
            rows = []
            row_elements = table_element.find_elements(By.TAG_NAME, "tr")[1:]  # Skip header row
            
            for row in row_elements:
                cells = row.find_elements(By.TAG_NAME, "td")
                row_data = [cell.text.strip() for cell in cells]
                if row_data:  # Only add non-empty rows
                    rows.append(row_data)
            
            return {
                'headers': headers,
                'rows': rows,
                'row_count': len(rows)
            }
            
        except Exception as e:
            logger.warning(f"Failed to extract table data: {e}")
            return {'headers': [], 'rows': [], 'row_count': 0}
    
    def save_report_data(self, report_data: ReportData, output_dir: str = "output") -> None:
        """Save the downloaded CSV file with the report name."""
        try:
            os.makedirs(output_dir, exist_ok=True)
            
            logger.info(f"Processing report: {report_data.report_name}")
            logger.info(f"CSV files tracked: {report_data.csv_files}")
            
            # Create the final filename based on the report name
            report_name_clean = report_data.report_name.replace(' ', '_').replace('/', '_').replace('\\', '_')
            final_csv_file = os.path.join(output_dir, f"{report_name_clean}.csv")
            
            # Check if we have a downloaded CSV file
            if report_data.csv_files:
                for csv_file_path in report_data.csv_files:
                    logger.info(f"Processing CSV file: {csv_file_path}")
                    if os.path.exists(csv_file_path):
                        logger.info(f"Renaming {csv_file_path} to {final_csv_file}")
                        
                        # Copy the downloaded CSV to the final location with the report name
                        import shutil
                        shutil.copy2(csv_file_path, final_csv_file)
                        
                        logger.info(f"Report CSV saved as: {final_csv_file}")
                        
                        # Remove the original downloaded file if it's different from the final file
                        if csv_file_path != final_csv_file:
                            try:
                                os.remove(csv_file_path)
                                logger.info(f"Removed temporary file: {csv_file_path}")
                            except Exception as e:
                                logger.warning(f"Could not remove temporary file {csv_file_path}: {e}")
                        return  # Successfully processed, exit
                    else:
                        logger.warning(f"CSV file not found: {csv_file_path}")
            
            # If no CSV files were tracked, try to find the most recent CSV file in the output directory
            logger.info("No CSV files tracked, looking for recent CSV files in output directory")
            try:
                existing_files = os.listdir(output_dir)
                csv_files = [f for f in existing_files if f.endswith('.csv')]
                logger.info(f"Found CSV files in output directory: {csv_files}")
                
                if csv_files:
                    # Find the most recently modified CSV file
                    csv_files_with_time = []
                    for csv_file in csv_files:
                        file_path = os.path.join(output_dir, csv_file)
                        if os.path.exists(file_path):
                            mod_time = os.path.getmtime(file_path)
                            csv_files_with_time.append((file_path, mod_time))
                    
                    if csv_files_with_time:
                        # Sort by modification time (most recent first)
                        csv_files_with_time.sort(key=lambda x: x[1], reverse=True)
                        most_recent_csv = csv_files_with_time[0][0]
                        
                        logger.info(f"Most recent CSV file: {most_recent_csv}")
                        
                        # Rename the most recent CSV file
                        if most_recent_csv != final_csv_file:
                            import shutil
                            shutil.move(most_recent_csv, final_csv_file)
                            logger.info(f"Renamed {most_recent_csv} to {final_csv_file}")
                        else:
                            logger.info(f"CSV file already has correct name: {final_csv_file}")
                        return
                
            except Exception as e:
                logger.warning(f"Could not process existing CSV files: {e}")
            
            logger.warning(f"No CSV files found for report: {report_data.report_name}")
            
        except Exception as e:
            logger.error(f"Error saving report data: {e}")
    
    def run(self) -> None:
        """Main method to execute the scraping process."""
        try:
            logger.info("Starting LotoBet scraper...")
            
            # Initialize WebDriver
            self.setup_driver()
            
            # Login
            if not self.login():
                logger.error("Login failed. Exiting.")
                return
            
            # Navigate to reports
            if not self.navigate_to_reports():
                logger.error("Failed to navigate to reports. Exiting.")
                return
            
            # Get list of reports (filtered to target reports only)
            reports = self.get_report_list()
            if not reports:
                logger.warning("No target reports found.")
                return
            
            logger.info(f"Found {len(reports)} target reports to scrape: {[r['name'] for r in reports]}")
            
            # Scrape each report
            scraped_data = []
            for i, report_info in enumerate(reports, 1):
                logger.info(f"Processing report {i}/{len(reports)}: {report_info.get('name', 'Unknown')}")
                
                report_data = self.scrape_report_with_enhancements(report_info)
                if report_data:
                    self.save_report_data(report_data)
                    scraped_data.append(report_data)
                
                # Add delay between reports to be respectful
                time.sleep(2)
            
            logger.info(f"Scraping completed. Processed {len(scraped_data)} target reports successfully.")
            
        except Exception as e:
            logger.error(f"Scraping failed: {e}")
        finally:
            self.cleanup()
    
    def cleanup(self) -> None:
        """Clean up resources."""
        if self.driver:
            self.driver.quit()
            logger.info("WebDriver closed")

def main():
    """Main entry point."""
    # Load configuration
    config = ScraperConfig.from_env()
    
    # Validate configuration
    if not config.username or not config.password:
        print("Error: LOTOBET_USERNAME and LOTOBET_PASSWORD environment variables must be set")
        print("Set them in a .env file or as environment variables")
        return
    
    # Create and run scraper
    scraper = LotoBetScraper(config)
    scraper.run()

if __name__ == "__main__":
    main()
