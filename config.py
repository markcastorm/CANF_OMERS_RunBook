"""
Configuration file for CANF_OMERS_RunBook
Contains all constants, selectors, output schema, and runtime settings
"""

import os
from datetime import datetime

# ============================================================================
# RUNTIME SETTINGS
# ============================================================================

# Target year for processing (None = latest year, or specify year like 2024)
TARGET_YEAR = None

# Process all available years (overrides TARGET_YEAR)
PROCESS_ALL_YEARS = False

# Enable data validation (context-aware quality checks)
ENABLE_VALIDATION = True  # Set to False to disable validation
VALIDATION_MODE = 'warn'  # 'warn' = log warnings but continue, 'strict' = fail on errors

# Use timestamped folders for organization
USE_TIMESTAMPED_FOLDERS = True

# Debug mode (verbose logging)
DEBUG_MODE = True

# Browser settings
HEADLESS_MODE = False  # Show browser window for debugging

# Continue processing on errors
CONTINUE_ON_ERROR = True

# ============================================================================
# TIMESTAMPS
# ============================================================================

# Generate timestamp once for consistent folder naming across the run
RUN_TIMESTAMP = datetime.now().strftime('%Y%m%d_%H%M%S')

# ============================================================================
# DIRECTORIES
# ============================================================================

# Base directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_INFO_DIR = os.path.join(BASE_DIR, 'project_information')

# Output directories with timestamping support
if USE_TIMESTAMPED_FOLDERS:
    DOWNLOADS_DIR = os.path.join(BASE_DIR, 'downloads', RUN_TIMESTAMP)
    OUTPUT_DIR = os.path.join(BASE_DIR, 'output', RUN_TIMESTAMP)
    LOGS_DIR = os.path.join(BASE_DIR, 'logs', RUN_TIMESTAMP)
else:
    DOWNLOADS_DIR = os.path.join(BASE_DIR, 'downloads')
    OUTPUT_DIR = os.path.join(BASE_DIR, 'output')
    LOGS_DIR = os.path.join(BASE_DIR, 'logs')

# Latest folder for persistent access to current outputs
LATEST_OUTPUT_DIR = os.path.join(BASE_DIR, 'output', 'latest')

# ============================================================================
# WEB SCRAPING SETTINGS
# ============================================================================

# Target website
BASE_URL = 'https://www.omers.com/annual-reporting'

# Selenium settings
PAGE_LOAD_TIMEOUT = 30  # seconds
ELEMENT_WAIT_TIMEOUT = 10  # seconds
DOWNLOAD_TIMEOUT = 300  # seconds (5 minutes for large PDFs)

# Download settings
DOWNLOAD_DELAY = 1.0  # seconds between downloads
MAX_DOWNLOAD_RETRIES = 3
RETRY_DELAY = 2.0  # seconds

# Parallel download settings
PARALLEL_DOWNLOADS = True
MAX_WORKERS = 3  # Number of concurrent downloads

# ============================================================================
# CSS SELECTORS & WEB ELEMENTS
# ============================================================================

SELECTORS = {
    # Cookie consent banner (TrustArc)
    'cookie_banner': '#consent_blackbar',
    'cookie_accept_button': '#truste-consent-button',  # "Accept All" button

    # Main content area
    'main_content': 'main.content-container#main-layout',

    # Annual report sections (grouped by year)
    'report_sections': 'div.container-fluid',
    'section_heading': 'h3',

    # Download boxes for each report
    'download_boxes': 'div.download-box',
    'file_name': 'span.file-name',
    'file_extension': 'span.file-extension',
    'download_link': 'a[download]',
    'file_size': 'span.file-size',
}

# ============================================================================
# PDF PARSING SETTINGS
# ============================================================================

# Keywords to locate the "Investments at Fair Value and Cost" table
PDF_TABLE_KEYWORDS = [
    'Investments at Fair Value and Cost',
    'As at December 31',
    'Fair Value',
    'Cost',
]

# Section header to search for
PDF_SECTION_TITLE = 'Investments at Fair Value and Cost'

# Table structure patterns
TABLE_HEADERS = ['Fair Value', 'Cost']

# Section detection patterns - determines which section of the table we're in
# Format: 'Section Name': {
#     'patterns': [list of strings to match],
#     'exclude': [list of strings that disqualify the match],
#     'flags': {flag_name: value} - optional flags to set when entering this section
# }
PDF_SECTION_PATTERNS = {
    'Fixed Income': {
        'patterns': ['Fixed Income'],
        'exclude': ['Total'],
    },
    'Public Equities': {
        'patterns': ['Public Equities', 'Public Equity', 'Equities'],  # 2023 uses just "Equities"
        'exclude': ['Total', 'Private'],
        'flags': {'in_public_equities': True},
    },
    'Private Equities': {
        'patterns': ['Private Equit'],  # Matches both "Private Equity" and "Private Equities"
        'exclude': [],
        'flags': {'in_public_equities': False},
    },
    'Real Assets': {
        'patterns': ['Real Assets'],
        'exclude': ['Total'],
    },
    'Investment-Related Assets': {
        'patterns': ['Investment-Related Assets'],
        'exclude': ['Total'],
    },
    'Investment-Related Liabilities': {
        'patterns': ['Investment-Related Liabilities'],
        'exclude': ['Total'],
    },
}

# Asset class names as they appear in the PDF
PDF_ASSET_MAPPINGS = {
    # Fixed Income
    'ILBONDS': ['Inflation-linked bonds', 'Inflation linked bonds'],
    'DOMESTICNOMINALGOVERNMENTBONDS': ['Canadian nominal bonds and debentures'],
    'FOREIGNNOMINALGOVERNMENTBONDS': ['Non-Canadian nominal bonds and debentures'],
    'PRIVATEDEBT': ['Private debt and mortgages'],
    'FIXEDINCOME': ['Total Fixed Income'],

    # Public Equities
    'DOMESTICEQUITIES': ['Canadian public equities', 'Canadian Public Equities', 'Canadian'],  # Handles both 2023 and 2024 formats
    'FOREIGNEQUITIES': ['Non-Canadian public equities', 'Non-Canadian Public Equities', 'Non-Canadian'],
    'EQUITIES': ['Total Public Equities', 'Total Public Equit'],  # Full and truncated versions

    # Private Equities
    'PRIVATEEQUITY': ['Private Equit'],  # Full line: "Private Equities (ii)" or "Private Equities (i)(ii)"

    # Total Equities
    'LISTEDANDPRIVATEEQUITIES': ['Total Equities'],

    # Real Assets
    'INFRASTRUCTURE': ['Infrastructure investments'],
    'REALESTATE': ['Real Estate investments'],
    'REALASSETS': ['Total Real Assets'],

    # Short-term
    'CASH': ['Cash and short-term deposits'],

    # Total Investments
    'TOTAL': ['Total Investments'],

    # Investment-Related Assets
    'INVESTMENTRECEIVABLES': ['Investment receivables'],
    'DEFERREDANDPREPAIDASSETS': ['Deferred, prepaid and other assets'],
    'DERIVATIVES': ['Derivatives'],  # Under Investment-Related Assets
    'PENDINGTRADES': ['Pending trades'],  # Under Investment-Related Assets
    'TOTALINVESTMENTASSETS': ['Total Investment-Related Assets'],

    # Investment-Related Liabilities
    'INVESTMENTLIABILITIES': ['Investment liabilities'],
    'LIABILITIESDERIVATIVES': ['Derivatives'],  # Under Investment-Related Liabilities
    'LIABILITIESPENDINGTRADES': ['Pending trades'],  # Under Investment-Related Liabilities
    'TOTALINVESTMENTRELATEDLIABILITIES': ['Total Investment-Related Liabilities'],

    # Net Investment Assets
    'NETINVESTMENTASSETS': ['Net Investment Assets'],
}

# ============================================================================
# OUTPUT SCHEMA - COLUMN DEFINITIONS
# ============================================================================

# Define all output columns with metadata
# Format: (code, description, asset_code, metric, unit, value_type)
OUTPUT_COLUMNS = [
    # All Fair Value columns first, then all Cost columns
    # This matches the expected CSV format

    # Fixed Income - Fair Value
    ('OMERS.ILBONDS.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Inflation-Linked Bonds, Fair Value',
     'ILBONDS', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.DOMESTICNOMINALGOVERNMENTBONDS.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Canadaian Nominal Bonds and Debentures, Fair Value',
     'DOMESTICNOMINALGOVERNMENTBONDS', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.FOREIGNNOMINALGOVERNMENTBONDS.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Non-Canadian Nominal Bonds and Debentures, Fair Value',
     'FOREIGNNOMINALGOVERNMENTBONDS', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.PRIVATEDEBT.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Private Debt and Mortgages, Fair Value',
     'PRIVATEDEBT', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.FIXEDINCOME.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Fixed Income, Fair Value',
     'FIXEDINCOME', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    # Public Equities - Fair Value
    ('OMERS.DOMESTICEQUITIES.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Canadian Public Equities, Fair Value',
     'DOMESTICEQUITIES', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.FOREIGNEQUITIES.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Non-Canadian Public Equities, Fair Value',
     'FOREIGNEQUITIES', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.EQUITIES.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Public Equity, Fair Value',
     'EQUITIES', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    # Private Equities - Fair Value
    ('OMERS.DOMESTICPRIVATEEQUITY.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Canadian Private Equities, Fair Value',
     'DOMESTICPRIVATEEQUITY', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.FOREIGNPRIVATEEQUITY.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Non-Canadian Private Equities, Fair Value',
     'FOREIGNPRIVATEEQUITY', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.PRIVATEEQUITY.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Private Equity, Fair Value',
     'PRIVATEEQUITY', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    # Total Equities - Fair Value
    ('OMERS.LISTEDANDPRIVATEEQUITIES.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Equities, Fair Value',
     'LISTEDANDPRIVATEEQUITIES', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    # Real Assets - Fair Value
    ('OMERS.INFRASTRUCTURE.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Infrastructure Investments, Fair Value',
     'INFRASTRUCTURE', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.REALESTATE.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Real Estate Investments, Fair Value',
     'REALESTATE', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.REALASSETS.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Real Assets, Fair Value',
     'REALASSETS', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    # Short-Term - Fair Value
    ('OMERS.CASH.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Cash and Short-Term Deposits, Fair Value',
     'CASH', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    # Total Investments - Fair Value
    ('OMERS.TOTAL.LEVEL.REPORTED.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Investments, Fair Value',
     'TOTAL', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    # Investment-Related Assets - Fair Value
    ('OMERS.INVESTMENTRECEIVABLES.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Investment Receivables, Fair Value',
     'INVESTMENTRECEIVABLES', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.DEFERREDANDPREPAIDASSETS.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Deferred, prepaid and other assets, Fair Value',
     'DEFERREDANDPREPAIDASSETS', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.DERIVATIVES.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Investment-Related Assets, Derivatives, Fair Value',
     'DERIVATIVES', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.PENDINGTRADES.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Investment-Related Assets, Pending Trades, Fair Value',
     'PENDINGTRADES', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.TOTALINVESTMENTASSETS.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Investment-Related Assets, Fair Value',
     'TOTALINVESTMENTASSETS', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    # Investment-Related Liabilities - Fair Value
    ('OMERS.INVESTMENTLIABILITIES.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Investment liabilities, Fair Value',
     'INVESTMENTLIABILITIES', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.LIABILITIESDERIVATIVES.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Investment liabilities, Derivatives, Fair Value',
     'LIABILITIESDERIVATIVES', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.LIABILITIESPENDINGTRADES.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Investment liabilities, Pending Trades, Fair Value',
     'LIABILITIESPENDINGTRADES', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    ('OMERS.TOTALINVESTMENTRELATEDLIABILITIES.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Investment-Related Liabilities, Fair Value',
     'TOTALINVESTMENTRELATEDLIABILITIES', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    # Net Investment Assets - Fair Value
    ('OMERS.NETINVESTMENTASSETS.LEVEL.NONE.A.1@OMERS',
     'OMERS Investments at Fair Value and Cost, Net Investment Assets, Fair Value',
     'NETINVESTMENTASSETS', 'LEVEL', 'CAD millions', 'FAIRVALUE'),

    # Fixed Income - Cost
    ('OMERS.ILBONDS.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Inflation-Linked Bonds, Cost',
     'ILBONDS', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.DOMESTICNOMINALGOVERNMENTBONDS.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Canadaian Nominal Bonds and Debentures, Cost',
     'DOMESTICNOMINALGOVERNMENTBONDS', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.FOREIGNNOMINALGOVERNMENTBONDS.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Non-Canadian Nominal Bonds and Debentures, Cost',
     'FOREIGNNOMINALGOVERNMENTBONDS', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.PRIVATEDEBT.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Private Debt and Mortgages, Cost',
     'PRIVATEDEBT', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.FIXEDINCOME.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Fixed Income, Cost',
     'FIXEDINCOME', 'LEVEL', 'CAD millions', 'COST'),

    # Public Equities - Cost
    ('OMERS.DOMESTICEQUITIES.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Canadian Public Equities, Cost',
     'DOMESTICEQUITIES', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.FOREIGNEQUITIES.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Non-Canadian Public Equities, Cost',
     'FOREIGNEQUITIES', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.EQUITIES.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Public Equity, Cost',
     'EQUITIES', 'LEVEL', 'CAD millions', 'COST'),

    # Private Equities - Cost
    ('OMERS.DOMESTICPRIVATEEQUITY.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Canadian Private Equities, Cost',
     'DOMESTICPRIVATEEQUITY', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.FOREIGNPRIVATEEQUITY.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Non-Canadian Private Equities, Cost',
     'FOREIGNPRIVATEEQUITY', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.PRIVATEEQUITY.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Private Equity, Cost',
     'PRIVATEEQUITY', 'LEVEL', 'CAD millions', 'COST'),

    # Total Equities - Cost
    ('OMERS.LISTEDANDPRIVATEEQUITIES.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Equities, Cost',
     'LISTEDANDPRIVATEEQUITIES', 'LEVEL', 'CAD millions', 'COST'),

    # Real Assets - Cost
    ('OMERS.INFRASTRUCTURE.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Infrastructure Investments, Cost',
     'INFRASTRUCTURE', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.REALESTATE.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Real Estate Investments, Cost',
     'REALESTATE', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.REALASSETS.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Real Assets, Cost',
     'REALASSETS', 'LEVEL', 'CAD millions', 'COST'),

    # Short-Term - Cost
    ('OMERS.CASH.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Cash and Short-Term Deposits, Cost',
     'CASH', 'LEVEL', 'CAD millions', 'COST'),

    # Total Investments - Cost
    ('OMERS.TOTAL.LEVEL.REPORTED.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Investments, Cost',
     'TOTAL', 'LEVEL', 'CAD millions', 'COST'),

    # Investment-Related Assets - Cost
    ('OMERS.INVESTMENTRECEIVABLES.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Investment Receivables, Cost',
     'INVESTMENTRECEIVABLES', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.DEFERREDANDPREPAIDASSETS.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Deferred, prepaid and other assets, Cost',
     'DEFERREDANDPREPAIDASSETS', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.DERIVATIVES.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Investment-Related Assets, Derivatives, Cost',
     'DERIVATIVES', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.PENDINGTRADES.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Investment-Related Assets, Pending Trades, Cost',
     'PENDINGTRADES', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.TOTALINVESTMENTASSETS.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Investment-Related Assets, Cost',
     'TOTALINVESTMENTASSETS', 'LEVEL', 'CAD millions', 'COST'),

    # Investment-Related Liabilities - Cost
    ('OMERS.INVESTMENTLIABILITIES.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Investment liabilities, Cost',
     'INVESTMENTLIABILITIES', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.LIABILITIESDERIVATIVES.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Investment liabilities, Derivatives, Cost',
     'LIABILITIESDERIVATIVES', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.LIABILITIESPENDINGTRADES.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Investment liabilities, Pending Trades, Cost',
     'LIABILITIESPENDINGTRADES', 'LEVEL', 'CAD millions', 'COST'),

    ('OMERS.TOTALINVESTMENTRELATEDLIABILITIES.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Total Investment-Related Liabilities, Cost',
     'TOTALINVESTMENTRELATEDLIABILITIES', 'LEVEL', 'CAD millions', 'COST'),

    # Net Investment Assets - Cost
    ('OMERS.NETINVESTMENTASSETS.LEVEL.NONE.A.2@OMERS',
     'OMERS Investments at Fair Value and Cost, Net Investment Assets, Cost',
     'NETINVESTMENTASSETS', 'LEVEL', 'CAD millions', 'COST'),

]

# ============================================================================
# OUTPUT FILE SETTINGS
# ============================================================================

# Output file naming
OUTPUT_FILE_PREFIX = 'CANF_OMERS'
DATA_FILE_SUFFIX = 'DATA'
META_FILE_SUFFIX = 'META'

# Generate output filenames
DATA_FILENAME = f'{OUTPUT_FILE_PREFIX}_{DATA_FILE_SUFFIX}_{RUN_TIMESTAMP}.xls'
META_FILENAME = f'{OUTPUT_FILE_PREFIX}_{META_FILE_SUFFIX}_{RUN_TIMESTAMP}.xls'
ZIP_FILENAME = f'{OUTPUT_FILE_PREFIX}_{RUN_TIMESTAMP}.zip'

# Excel formatting
EXCEL_NUMBER_FORMAT = '#,##0'  # Format for millions

# ============================================================================
# METADATA DEFAULTS
# ============================================================================

METADATA_DEFAULTS = {
    'FREQUENCY': 'Annual',
    'MULTIPLIER': '1',
    'AGGREGATION_TYPE': 'Average',
    'UNIT_TYPE': 'Level',
    'PROVIDER': 'OMERS',
    'SOURCE': 'Annual Reports',
    'COLLECTION_METHOD': 'Web Scraping',
    'DATA_TYPE': 'Investment Portfolio',
}

# ============================================================================
# VALIDATION SETTINGS
# ============================================================================

# File size validation
MIN_PDF_SIZE_KB = 100  # Minimum expected PDF size in KB

# Data validation
VALIDATE_REQUIRED_FIELDS = True
REQUIRED_ASSET_CLASSES = [
    'ILBONDS', 'DOMESTICNOMINALGOVERNMENTBONDS', 'FOREIGNNOMINALGOVERNMENTBONDS',
    'PRIVATEDEBT', 'FIXEDINCOME', 'DOMESTICEQUITIES', 'FOREIGNEQUITIES',
    'EQUITIES', 'PRIVATEEQUITY', 'LISTEDANDPRIVATEEQUITIES', 'INFRASTRUCTURE',
    'REALESTATE', 'REALASSETS', 'CASH', 'TOTAL', 'NETINVESTMENTASSETS'
]

# ============================================================================
# VALIDATION RULES (Context-Aware Quality Checks)
# ============================================================================

VALIDATION_RULES = {
    'sum_checks': [
        {
            'name': 'Fixed Income Components',
            'parent': 'FIXEDINCOME',
            'children': ['ILBONDS', 'DOMESTICNOMINALGOVERNMENTBONDS',
                        'FOREIGNNOMINALGOVERNMENTBONDS', 'PRIVATEDEBT'],
            'tolerance': 2.0  # Allow $2M rounding difference
        },
        {
            'name': 'Public Equity Components',
            'parent': 'EQUITIES',
            'children': ['DOMESTICEQUITIES', 'FOREIGNEQUITIES'],
            'tolerance': 1.0
        },
        {
            'name': 'Total Equities',
            'parent': 'LISTEDANDPRIVATEEQUITIES',
            'children': ['EQUITIES', 'PRIVATEEQUITY'],
            'tolerance': 1.0
        },
        {
            'name': 'Real Assets Components',
            'parent': 'REALASSETS',
            'children': ['INFRASTRUCTURE', 'REALESTATE'],
            'tolerance': 1.0
        },
    ],
    'range_checks': [
        {
            'name': 'Total Assets Sanity Check',
            'field': 'TOTAL',
            'min': 100000,  # OMERS should have >$100B assets
            'max': 500000,  # and <$500B
        },
        {
            'name': 'Public Equity Percentage',
            'field': 'EQUITIES',
            'min_percent': 5,   # Should be at least 5% of total
            'max_percent': 40,  # Should be at most 40% of total
            'total_field': 'TOTAL',
        }
    ],
    'ratio_checks': [
        {
            'name': 'Domestic vs Foreign Equity Ratio',
            'field1': 'DOMESTICEQUITIES',
            'field2': 'FOREIGNEQUITIES',
            'max_ratio': 20,  # Foreign shouldn't be >20x domestic
        }
    ]
}

# ============================================================================
# LOGGING SETTINGS
# ============================================================================

LOG_FILENAME = f'canf_omers_{RUN_TIMESTAMP}.log'
LOG_LEVEL_CONSOLE = 'INFO'
LOG_LEVEL_FILE = 'DEBUG'

# ============================================================================
# CONSTANTS
# ============================================================================

# User agent for HTTP requests
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

# Report types to identify
REPORT_TYPES = {
    'annual': ['Annual Report', 'annual report'],
    'midyear': ['Mid-Year Report', 'mid-year report', 'midyear'],
}

# Year range for processing (if PROCESS_ALL_YEARS is True)
MIN_YEAR = 2020
MAX_YEAR = datetime.now().year

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_output_column_codes():
    """Get list of all output column codes"""
    return [col[0] for col in OUTPUT_COLUMNS]

def get_output_column_descriptions():
    """Get list of all output column descriptions"""
    return [col[1] for col in OUTPUT_COLUMNS]

def get_column_by_asset_and_type(asset_code, value_type):
    """
    Get column definition by asset code and value type (FAIRVALUE or COST)

    Args:
        asset_code: Asset code (e.g., 'ILBONDS')
        value_type: Value type ('FAIRVALUE' or 'COST')

    Returns:
        Column tuple or None if not found
    """
    for col in OUTPUT_COLUMNS:
        if col[2] == asset_code and col[5] == value_type:
            return col
    return None

def create_directories():
    """Create all necessary directories"""
    os.makedirs(DOWNLOADS_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(LOGS_DIR, exist_ok=True)
    os.makedirs(LATEST_OUTPUT_DIR, exist_ok=True)

# ============================================================================
# INITIALIZATION
# ============================================================================

# Create directories on import
create_directories()
