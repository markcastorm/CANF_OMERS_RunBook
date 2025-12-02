"""
Logging setup for CANF_OMERS_RunBook
Configures dual output: Console (INFO level) + File (DEBUG level)
"""

import logging
import os
import sys
from config import LOGS_DIR, LOG_FILENAME, LOG_LEVEL_CONSOLE, LOG_LEVEL_FILE


def setup_logger(name='canf_omers', console_level=None, file_level=None):
    """
    Configure logging with dual output: console and file

    Args:
        name: Logger name
        console_level: Console logging level (default from config)
        file_level: File logging level (default from config)

    Returns:
        Configured logger instance
    """
    # Use config defaults if not specified
    console_level = console_level or LOG_LEVEL_CONSOLE
    file_level = file_level or LOG_LEVEL_FILE

    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)  # Set to lowest level, handlers will filter

    # Prevent duplicate handlers if logger already exists
    if logger.handlers:
        return logger

    # Create formatters
    detailed_formatter = logging.Formatter(
        fmt='%(asctime)s | %(name)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    console_formatter = logging.Formatter(
        fmt='%(levelname)-8s | %(message)s'
    )

    # Console handler (INFO level)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, console_level))
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # File handler (DEBUG level)
    log_file_path = os.path.join(LOGS_DIR, LOG_FILENAME)
    os.makedirs(os.path.dirname(log_file_path), exist_ok=True)

    file_handler = logging.FileHandler(log_file_path, mode='w', encoding='utf-8')
    file_handler.setLevel(getattr(logging, file_level))
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)

    logger.info(f'Logger initialized: {name}')
    logger.debug(f'Log file: {log_file_path}')

    # Silence noisy third-party loggers
    silence_noisy_loggers()

    return logger


def silence_noisy_loggers():
    """Silence or reduce verbosity of noisy third-party loggers"""
    noisy_loggers = [
        'pdfminer',
        'pdfplumber',
        'PIL',
        'urllib3',
        'selenium',
        'selenium.webdriver.remote.remote_connection',
        'camelot',
        'ghostscript',
        'matplotlib',
        'fontTools',
    ]

    for logger_name in noisy_loggers:
        logging.getLogger(logger_name).setLevel(logging.WARNING)


def get_logger(name='canf_omers'):
    """
    Get existing logger or create new one

    Args:
        name: Logger name

    Returns:
        Logger instance
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        return setup_logger(name)
    return logger


# ============================================================================
# MODULE-LEVEL INITIALIZATION
# ============================================================================

# Create default logger when module is imported
default_logger = setup_logger()
