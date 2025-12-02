"""
PDF parser for OMERS annual reports
Extracts investment data from "Investments at Fair Value and Cost" table
"""

import os
import re
import pdfplumber
from config import (
    PDF_ASSET_MAPPINGS, PDF_TABLE_KEYWORDS, PDF_SECTION_TITLE,
    VALIDATE_REQUIRED_FIELDS, REQUIRED_ASSET_CLASSES
)
from logger_setup import get_logger

logger = get_logger(__name__)


class OMERSParser:
    """Parser for OMERS annual report PDFs"""

    def __init__(self):
        """Initialize the parser"""
        self.extracted_data = {}

    def clean_number(self, text):
        """
        Extract numeric value from text

        Args:
            text: Text containing number

        Returns:
            Float value or None

        Examples:
            '$ 4,718' -> 4718.0
            '(18,289)' -> -18289.0
            '—' -> None
        """
        if not text or str(text).strip() in ['', '—', '-', 'N/A', '–']:
            return None

        text = str(text).replace('$', '').replace(' ', '').strip()

        # Handle parentheses (negative numbers)
        is_negative = text.startswith('(') and text.endswith(')')
        if is_negative:
            text = text[1:-1]

        # Remove commas
        text = text.replace(',', '')

        # Try to convert to float
        try:
            value = float(text)
            return -value if is_negative else value
        except ValueError:
            return None

    def extract_numbers_from_line(self, line):
        """
        Extract all numbers from a line

        Args:
            line: Text line from PDF

        Returns:
            List of numeric values
        """
        # Remove note references like '(note 4)' or '(i)', '(ii)', '(iii)'
        line_clean = re.sub(r'\(note\s+\d+\)', '', line, flags=re.IGNORECASE)
        line_clean = re.sub(r'\(i+\)', '', line_clean)  # Remove (i), (ii), (iii)

        # Pattern to match numbers: either in parentheses (negative) or regular
        pattern = r'\([\d,]+\)|\d{1,3}(?:,\d{3})*(?:\.\d+)?'
        matches = re.findall(pattern, line_clean)

        numbers = []
        for match in matches:
            num = self.clean_number(match)
            if num is not None:
                numbers.append(num)

        return numbers

    def find_table_page(self, pdf_path):
        """
        Find the page containing the investments table

        Args:
            pdf_path: Path to PDF file

        Returns:
            Tuple of (page_number, lines) or (None, None)
        """
        logger.info(f'Searching for table in PDF: {pdf_path}')

        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    text = page.extract_text()

                    if text and PDF_SECTION_TITLE in text:
                        logger.info(f'Found table on page {page_num}')

                        # Extract lines
                        lines = text.split('\n')

                        # Find table boundaries
                        table_lines = []
                        in_table = False

                        for i, line in enumerate(lines):
                            # Start capturing when we see the table title
                            if any(keyword in line for keyword in PDF_TABLE_KEYWORDS):
                                in_table = True

                            if in_table:
                                table_lines.append(line)

                                # Stop when we reach Net Investment Assets
                                if 'Net Investment Assets' in line:
                                    # Get a few more lines
                                    for j in range(i+1, min(i+3, len(lines))):
                                        table_lines.append(lines[j])
                                    break

                        logger.debug(f'Extracted {len(table_lines)} lines from table')
                        return page_num, table_lines

        except Exception as e:
            logger.error(f'Error reading PDF: {e}', exc_info=True)
            return None, None

        logger.warning('Table not found in PDF')
        return None, None

    def parse_table_lines(self, lines, year):
        """
        Parse table lines and extract data

        Args:
            lines: List of text lines from table
            year: Year being processed (for logging)

        Returns:
            Dictionary with extracted data: {asset_code: {'fair_value': X, 'cost': Y}}
        """
        logger.info(f'Parsing table for year {year}')

        extracted = {}
        current_section = None
        in_public_equities = False

        for line_num, line in enumerate(lines):
            # Track sections for context-dependent matching
            if 'Fixed Income' in line and 'Total' not in line:
                current_section = 'Fixed Income'
            elif 'Public Equities' in line or ('Equities' in line and 'Total' not in line and 'Private' not in line):
                # Handles both "Public Equities" (2024) and "Equities" (2023) section headers
                current_section = 'Public Equities'
                in_public_equities = True
            elif 'Private Equit' in line:  # Matches both "Private Equity" (2022) and "Private Equities" (2024)
                current_section = 'Private Equities'
                in_public_equities = False
            elif 'Real Assets' in line and 'Total' not in line:
                current_section = 'Real Assets'
            elif 'Investment-Related Assets' in line and 'Total' not in line:
                current_section = 'Investment-Related Assets'
            elif 'Investment-Related Liabilities' in line and 'Total' not in line:
                current_section = 'Investment-Related Liabilities'

            # Check for orphan number rows (e.g., Total Public Equity with no label)
            numbers_in_line = self.extract_numbers_from_line(line)
            line_text_only = re.sub(r'[\d,\.\$\(\)\s—–-]+', '', line).strip()

            if len(numbers_in_line) == 4 and not line_text_only and current_section == 'Public Equities':
                # This is the Total Public Equity row (orphan numbers)
                asset_code = 'EQUITIES'
                extracted[asset_code] = {
                    'fair_value': numbers_in_line[0],
                    'cost': numbers_in_line[1],
                    'fair_value_prev': numbers_in_line[2],
                    'cost_prev': numbers_in_line[3]
                }
                logger.debug(f'Extracted {asset_code} (orphan row): FV={numbers_in_line[0]}, Cost={numbers_in_line[1]}')
                continue

            # Try to match each asset pattern
            for asset_code, patterns in PDF_ASSET_MAPPINGS.items():
                matched = False

                for pattern in patterns:
                    if pattern in line:
                        # Special handling for context-dependent matches

                        # Avoid matching "Non-Canadian" as "Canadian"
                        if asset_code == 'DOMESTICNOMINALGOVERNMENTBONDS' and 'Non-Canadian' in line:
                            matched = False
                        elif asset_code == 'DOMESTICEQUITIES' and 'Non-Canadian' in line:
                            matched = False
                        elif asset_code == 'DOMESTICEQUITIES' and 'Canadian' in line:
                            if in_public_equities or (line_num > 0 and 'Public Equities' in lines[line_num-1]):
                                matched = True
                        elif asset_code == 'FOREIGNEQUITIES' and 'Non-Canadian' in line:
                            if in_public_equities or (line_num > 0 and 'Public Equities' in lines[line_num-1]):
                                matched = True
                        elif asset_code == 'EQUITIES' and 'Total Public Equit' not in line:
                            # Skip non-total public equity lines (already handled by orphan row logic)
                            matched = False
                        elif asset_code == 'DERIVATIVES' and pattern in line:
                            if current_section == 'Investment-Related Assets':
                                matched = True
                        elif asset_code == 'LIABILITIESDERIVATIVES' and pattern in line:
                            if current_section == 'Investment-Related Liabilities':
                                matched = True
                        elif asset_code == 'PENDINGTRADES' and pattern in line:
                            if current_section == 'Investment-Related Assets':
                                matched = True
                        elif asset_code == 'LIABILITIESPENDINGTRADES' and pattern in line:
                            if current_section == 'Investment-Related Liabilities':
                                matched = True
                        else:
                            matched = True

                        if matched:
                            # Extract numbers from this line
                            numbers = self.extract_numbers_from_line(line)

                            # Expected format: [current_FV, current_Cost, prev_FV, prev_Cost]
                            if len(numbers) >= 4:
                                extracted[asset_code] = {
                                    'fair_value': numbers[0],
                                    'cost': numbers[1],
                                    'fair_value_prev': numbers[2],
                                    'cost_prev': numbers[3]
                                }
                                logger.debug(f'Extracted {asset_code}: FV={numbers[0]}, Cost={numbers[1]}')
                            else:
                                logger.warning(f'Expected 4 numbers for {asset_code}, found {len(numbers)}: {numbers}')

                            break

                if matched:
                    break

        logger.info(f'Extracted data for {len(extracted)} asset classes')
        return extracted

    def validate_extracted_data(self, data):
        """
        Validate that all required fields are present

        Args:
            data: Extracted data dictionary

        Returns:
            Boolean indicating if data is valid
        """
        if not VALIDATE_REQUIRED_FIELDS:
            return True

        missing = []
        for asset_code in REQUIRED_ASSET_CLASSES:
            if asset_code not in data:
                missing.append(asset_code)

        if missing:
            logger.error(f'Missing required asset classes: {missing}')
            return False

        logger.info('All required asset classes present')
        return True

    def parse_pdf(self, pdf_path, year=None):
        """
        Parse a single PDF and extract investment data

        Args:
            pdf_path: Path to PDF file
            year: Year of the report (optional, extracted from filename if not provided)

        Returns:
            Dictionary with extracted data for both current and previous year, or None if parsing failed
            Format: {
                current_year: {'year': YYYY, 'file_path': path, 'data': {...}},
                prev_year: {'year': YYYY-1, 'file_path': path, 'data': {...}}
            }
        """
        logger.info('=' * 80)
        logger.info(f'Parsing PDF: {pdf_path}')

        # Extract year from filename if not provided
        if year is None:
            filename = os.path.basename(pdf_path)
            year_match = re.search(r'20\d{2}', filename)
            if year_match:
                year = int(year_match.group(0))
            else:
                logger.warning('Could not extract year from filename')
                year = 'Unknown'

        logger.info(f'Report year: {year}')

        # Find table in PDF
        page_num, lines = self.find_table_page(pdf_path)

        if not lines:
            logger.error('Failed to find table in PDF')
            return None

        # Parse table lines
        data = self.parse_table_lines(lines, year)

        # Validate
        if not self.validate_extracted_data(data):
            logger.error('Data validation failed')
            return None

        # Split data into current year and previous year
        current_year_data = {}
        prev_year_data = {}

        for asset_code, values in data.items():
            # Current year data
            current_year_data[asset_code] = {
                'fair_value': values.get('fair_value'),
                'cost': values.get('cost')
            }

            # Previous year data
            prev_year_data[asset_code] = {
                'fair_value': values.get('fair_value_prev'),
                'cost': values.get('cost_prev')
            }

        # Create result for both years
        prev_year = year - 1 if isinstance(year, int) else year

        results = {
            year: {
                'year': year,
                'file_path': pdf_path,
                'data': current_year_data
            },
            prev_year: {
                'year': prev_year,
                'file_path': pdf_path,
                'data': prev_year_data
            }
        }

        # Store both years
        self.extracted_data[year] = results[year]
        self.extracted_data[prev_year] = results[prev_year]

        logger.info(f'Successfully parsed PDF for years {year} and {prev_year}')
        logger.info('=' * 80)

        return results

    def parse_multiple_pdfs(self, pdf_list):
        """
        Parse multiple PDFs

        Args:
            pdf_list: List of dictionaries with 'year' and 'file_path' keys

        Returns:
            Dictionary mapping year to extracted data
        """
        logger.info(f'Parsing {len(pdf_list)} PDF(s)')

        results = {}

        for pdf_info in pdf_list:
            year = pdf_info.get('year')
            file_path = pdf_info.get('file_path')

            if not file_path or not os.path.exists(file_path):
                logger.warning(f'Skipping invalid file: {file_path}')
                continue

            result = self.parse_pdf(file_path, year)

            if result:
                results[year] = result

        logger.info(f'Successfully parsed {len(results)}/{len(pdf_list)} PDF(s)')

        return results


def main():
    """Main entry point for standalone testing"""
    # Test with the 2024 PDF
    test_pdf = r"C:\Users\Mark Castro\Documents\CANF_OMERS_RunBook\downloads\20251201_113651\2024\OMERS_2024_Annual_Report_FINAL-ua.pdf"

    parser = OMERSParser()
    result = parser.parse_pdf(test_pdf, year=2024)

    if result:
        print('\n' + '=' * 80)
        print('PARSING SUCCESSFUL')
        print('=' * 80)
        print(f"\nYear: {result['year']}")
        print(f"File: {result['file_path']}")
        print(f"\nExtracted {len(result['data'])} asset classes:\n")

        for asset_code, values in sorted(result['data'].items()):
            print(f"{asset_code:40s} | FV: {values['fair_value']:>10} | Cost: {values['cost']:>10}")

        return result
    else:
        print('\n' + '=' * 80)
        print('PARSING FAILED')
        print('=' * 80)
        return None


if __name__ == '__main__':
    main()
