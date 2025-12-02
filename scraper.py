"""
Web scraper for OMERS annual reports
Handles browser automation, cookie consent, and PDF downloading
"""

import os
import time
import re
import requests
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium_stealth import stealth

from config import (
    BASE_URL, DOWNLOADS_DIR, SELECTORS, PAGE_LOAD_TIMEOUT,
    ELEMENT_WAIT_TIMEOUT, DOWNLOAD_DELAY, MAX_DOWNLOAD_RETRIES,
    RETRY_DELAY, PARALLEL_DOWNLOADS, MAX_WORKERS, USER_AGENT,
    REPORT_TYPES, TARGET_YEAR, PROCESS_ALL_YEARS, MIN_YEAR, MAX_YEAR,
    MIN_PDF_SIZE_KB, HEADLESS_MODE
)
from logger_setup import get_logger

logger = get_logger(__name__)


class OMERSScraper:
    """Web scraper for OMERS annual reports"""

    def __init__(self):
        """Initialize the scraper"""
        self.driver = None
        self.reports_metadata = []

    def setup_driver(self):
        """Configure and initialize the Chrome WebDriver"""
        logger.info('Setting up Chrome WebDriver...')

        options = webdriver.ChromeOptions()

        # Headless mode
        if HEADLESS_MODE:
            options.add_argument('--headless=new')
            logger.info('Running in headless mode')

        # Anti-detection settings
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument(f'user-agent={USER_AGENT}')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')

        # Disable images for faster loading (optional)
        # prefs = {'profile.managed_default_content_settings.images': 2}
        # options.add_experimental_option('prefs', prefs)

        try:
            self.driver = webdriver.Chrome(options=options)

            # Apply selenium-stealth to avoid detection
            stealth(
                self.driver,
                languages=["en-US", "en"],
                vendor="Google Inc.",
                platform="Win32",
                webgl_vendor="Intel Inc.",
                renderer="Intel Iris OpenGL Engine",
                fix_hairline=True,
            )

            self.driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
            logger.info('Chrome WebDriver initialized successfully')

        except Exception as e:
            logger.error(f'Failed to initialize WebDriver: {e}')
            raise

    def close_driver(self):
        """Close the WebDriver"""
        if self.driver:
            logger.info('Closing WebDriver...')
            self.driver.quit()
            self.driver = None

    def handle_cookie_consent(self):
        """Handle TrustArc cookie consent banner"""
        logger.info('Checking for cookie consent banner...')

        try:
            # Wait for cookie banner to appear
            cookie_banner = WebDriverWait(self.driver, ELEMENT_WAIT_TIMEOUT).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS['cookie_banner']))
            )
            logger.debug('Cookie consent banner detected')

            # Click "Accept All" button
            accept_button = WebDriverWait(self.driver, ELEMENT_WAIT_TIMEOUT).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, SELECTORS['cookie_accept_button']))
            )
            accept_button.click()
            logger.info('Clicked "Accept All" on cookie consent banner')

            # Wait for banner to disappear
            time.sleep(1)

        except TimeoutException:
            logger.info('No cookie consent banner found (may have been accepted previously)')

        except Exception as e:
            logger.warning(f'Error handling cookie consent: {e}')

    def navigate_to_reports_page(self):
        """Navigate to the OMERS reports page"""
        logger.info(f'Navigating to: {BASE_URL}')

        try:
            self.driver.get(BASE_URL)
            logger.info('Page loaded successfully')

            # Handle cookie consent
            self.handle_cookie_consent()

            # Wait for main content to load
            WebDriverWait(self.driver, ELEMENT_WAIT_TIMEOUT).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, SELECTORS['main_content']))
            )
            logger.info('Main content loaded')

        except Exception as e:
            logger.error(f'Failed to navigate to reports page: {e}')
            raise

    def extract_year_from_text(self, text):
        """
        Extract year from text (e.g., "Download the 2024 Annual Report" -> 2024)

        Args:
            text: Text containing year

        Returns:
            Year as integer or None
        """
        match = re.search(r'20\d{2}', text)
        if match:
            return int(match.group(0))
        return None

    def is_annual_report(self, title):
        """
        Check if a report title indicates an annual report (not mid-year)

        Args:
            title: Report title text

        Returns:
            Boolean indicating if it's an annual report
        """
        title_lower = title.lower()

        # Check for annual report keywords
        is_annual = any(keyword.lower() in title_lower for keyword in REPORT_TYPES['annual'])

        # Check for mid-year keywords (exclude these)
        is_midyear = any(keyword.lower() in title_lower for keyword in REPORT_TYPES['midyear'])

        return is_annual and not is_midyear

    def find_reports(self):
        """
        Find all annual report download links on the page

        Returns:
            List of report metadata dictionaries
        """
        logger.info('Scanning page for annual reports...')
        reports = []

        try:
            # Find all report sections (grouped by year)
            sections = self.driver.find_elements(By.CSS_SELECTOR, SELECTORS['report_sections'])
            logger.debug(f'Found {len(sections)} report sections')

            for section in sections:
                try:
                    # Extract year from section heading
                    heading = section.find_element(By.CSS_SELECTOR, SELECTORS['section_heading'])
                    heading_text = heading.text.strip()
                    year = self.extract_year_from_text(heading_text)

                    if not year:
                        continue

                    logger.debug(f'Processing section for year {year}')

                    # Find all download boxes in this section
                    download_boxes = section.find_elements(By.CSS_SELECTOR, SELECTORS['download_boxes'])

                    for box in download_boxes:
                        try:
                            # Extract file name
                            file_name_elem = box.find_element(By.CSS_SELECTOR, SELECTORS['file_name'])
                            file_name = file_name_elem.text.strip()

                            # Check if it's an annual report (not mid-year)
                            if not self.is_annual_report(file_name):
                                logger.debug(f'Skipping non-annual report: {file_name}')
                                continue

                            # Extract download link
                            link_elem = box.find_element(By.CSS_SELECTOR, SELECTORS['download_link'])
                            pdf_url = link_elem.get_attribute('href')

                            # Make URL absolute if needed
                            if pdf_url.startswith('//'):
                                pdf_url = 'https:' + pdf_url
                            elif not pdf_url.startswith('http'):
                                pdf_url = urljoin(BASE_URL, pdf_url)

                            # Extract file size (optional)
                            try:
                                file_size_elem = box.find_element(By.CSS_SELECTOR, SELECTORS['file_size'])
                                file_size = file_size_elem.text.strip()
                            except NoSuchElementException:
                                file_size = 'Unknown'

                            report_info = {
                                'year': year,
                                'title': file_name,
                                'url': pdf_url,
                                'file_size': file_size,
                            }

                            reports.append(report_info)
                            logger.info(f'Found annual report: {year} - {file_name} ({file_size})')

                        except NoSuchElementException as e:
                            logger.debug(f'Could not extract report info from download box: {e}')
                            continue

                except NoSuchElementException:
                    continue

        except Exception as e:
            logger.error(f'Error finding reports: {e}')
            raise

        logger.info(f'Found {len(reports)} annual report(s)')
        return reports

    def filter_reports_by_year(self, reports):
        """
        Filter reports based on TARGET_YEAR and PROCESS_ALL_YEARS settings

        Args:
            reports: List of report metadata dictionaries

        Returns:
            Filtered list of reports
        """
        if PROCESS_ALL_YEARS:
            # Filter by year range
            filtered = [r for r in reports if MIN_YEAR <= r['year'] <= MAX_YEAR]
            logger.info(f'Processing all years from {MIN_YEAR} to {MAX_YEAR}: {len(filtered)} report(s)')
            return filtered

        elif TARGET_YEAR:
            # Filter for specific year
            filtered = [r for r in reports if r['year'] == TARGET_YEAR]
            logger.info(f'Processing specific year {TARGET_YEAR}: {len(filtered)} report(s)')
            return filtered

        else:
            # Get latest year only
            if reports:
                latest_year = max(r['year'] for r in reports)
                filtered = [r for r in reports if r['year'] == latest_year]
                logger.info(f'Processing latest year {latest_year}: {len(filtered)} report(s)')
                return filtered

        return []

    def download_pdf(self, report_info):
        """
        Download a single PDF report

        Args:
            report_info: Report metadata dictionary

        Returns:
            Updated report_info with 'file_path' or None if failed
        """
        year = report_info['year']
        url = report_info['url']
        title = report_info['title']

        # Create year-specific subdirectory
        year_dir = os.path.join(DOWNLOADS_DIR, str(year))
        os.makedirs(year_dir, exist_ok=True)

        # Generate filename from URL
        filename = os.path.basename(url.split('?')[0])  # Remove query params
        if not filename.endswith('.pdf'):
            filename = f'{year}_Annual_Report.pdf'

        file_path = os.path.join(year_dir, filename)

        # Check if file already exists
        if os.path.exists(file_path):
            file_size_kb = os.path.getsize(file_path) / 1024
            if file_size_kb > MIN_PDF_SIZE_KB:
                logger.info(f'PDF already exists: {file_path} ({file_size_kb:.1f} KB)')
                report_info['file_path'] = file_path
                return report_info
            else:
                logger.warning(f'Existing file too small, re-downloading: {file_path}')

        # Download with retries
        for attempt in range(1, MAX_DOWNLOAD_RETRIES + 1):
            try:
                logger.info(f'Downloading {year} report (attempt {attempt}/{MAX_DOWNLOAD_RETRIES})...')
                logger.debug(f'URL: {url}')

                headers = {'User-Agent': USER_AGENT}
                response = requests.get(url, headers=headers, timeout=60, stream=True)
                response.raise_for_status()

                # Write to file
                with open(file_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)

                # Validate file size
                file_size_kb = os.path.getsize(file_path) / 1024
                if file_size_kb < MIN_PDF_SIZE_KB:
                    raise ValueError(f'Downloaded file too small: {file_size_kb:.1f} KB')

                logger.info(f'Successfully downloaded: {file_path} ({file_size_kb:.1f} KB)')
                report_info['file_path'] = file_path

                # Rate limiting
                time.sleep(DOWNLOAD_DELAY)

                return report_info

            except Exception as e:
                logger.warning(f'Download attempt {attempt} failed: {e}')
                if attempt < MAX_DOWNLOAD_RETRIES:
                    logger.info(f'Retrying in {RETRY_DELAY} seconds...')
                    time.sleep(RETRY_DELAY)
                else:
                    logger.error(f'Failed to download {year} report after {MAX_DOWNLOAD_RETRIES} attempts')
                    return None

    def download_reports(self, reports):
        """
        Download all reports (with optional parallel processing)

        Args:
            reports: List of report metadata dictionaries

        Returns:
            List of successfully downloaded report metadata
        """
        if not reports:
            logger.warning('No reports to download')
            return []

        logger.info(f'Starting download of {len(reports)} report(s)...')

        if PARALLEL_DOWNLOADS and len(reports) > 1:
            # Parallel downloads
            logger.info(f'Using parallel downloads with {MAX_WORKERS} workers')
            downloaded_reports = []

            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                future_to_report = {executor.submit(self.download_pdf, report): report for report in reports}

                for future in as_completed(future_to_report):
                    result = future.result()
                    if result:
                        downloaded_reports.append(result)

        else:
            # Sequential downloads
            logger.info('Using sequential downloads')
            downloaded_reports = []

            for report in reports:
                result = self.download_pdf(report)
                if result:
                    downloaded_reports.append(result)

        logger.info(f'Successfully downloaded {len(downloaded_reports)}/{len(reports)} report(s)')
        return downloaded_reports

    def run(self):
        """
        Execute the complete scraping workflow

        Returns:
            List of downloaded report metadata
        """
        try:
            logger.info('=== Starting OMERS Scraper ===')

            # Setup browser
            self.setup_driver()

            # Navigate to reports page
            self.navigate_to_reports_page()

            # Find all reports
            all_reports = self.find_reports()

            # Filter by year
            filtered_reports = self.filter_reports_by_year(all_reports)

            if not filtered_reports:
                logger.warning('No reports match the specified criteria')
                return []

            # Download reports
            downloaded_reports = self.download_reports(filtered_reports)

            logger.info('=== Scraper completed successfully ===')
            return downloaded_reports

        except Exception as e:
            logger.error(f'Scraper failed: {e}', exc_info=True)
            raise

        finally:
            self.close_driver()


def main():
    """Main entry point for standalone testing"""
    scraper = OMERSScraper()
    try:
        reports = scraper.run()

        print('\n' + '=' * 80)
        print('DOWNLOADED REPORTS:')
        print('=' * 80)

        for report in reports:
            print(f"\nYear: {report['year']}")
            print(f"Title: {report['title']}")
            print(f"File: {report['file_path']}")

        return reports

    except Exception as e:
        print(f'\nERROR: {e}')
        return []


if __name__ == '__main__':
    main()
