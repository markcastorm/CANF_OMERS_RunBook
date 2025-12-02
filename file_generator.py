"""
Excel file generator for CANF_OMERS_RunBook
Generates DATA and META Excel files from parsed investment data
"""

import os
import shutil
import zipfile
import xlwt
from config import (
    OUTPUT_COLUMNS, OUTPUT_DIR, LATEST_OUTPUT_DIR,
    DATA_FILENAME, META_FILENAME, ZIP_FILENAME,
    EXCEL_NUMBER_FORMAT, METADATA_DEFAULTS,
    OUTPUT_FILE_PREFIX, DATA_FILE_SUFFIX, META_FILE_SUFFIX
)
from logger_setup import get_logger

logger = get_logger(__name__)


class FileGenerator:
    """Generator for Excel output files"""

    def __init__(self):
        """Initialize the file generator"""
        self.data_file_path = None
        self.meta_file_path = None
        self.zip_file_path = None

    def create_data_file(self, parsed_data):
        """
        Create DATA Excel file with time series data

        Args:
            parsed_data: Dictionary mapping year to extracted data
                        Format: {year: {'data': {asset_code: {'fair_value': X, 'cost': Y}}}}

        Returns:
            Path to created DATA file
        """
        logger.info('Creating DATA Excel file')

        # Create workbook and worksheet
        workbook = xlwt.Workbook()
        worksheet = workbook.add_sheet('Data')

        # Define styles
        number_style = xlwt.XFStyle()
        number_style.num_format_str = EXCEL_NUMBER_FORMAT

        # Row 0: Column codes
        worksheet.write(0, 0, '')  # Empty first cell
        for col_idx, column_def in enumerate(OUTPUT_COLUMNS, start=1):
            code = column_def[0]
            worksheet.write(0, col_idx, code)

        # Row 1: Column descriptions
        worksheet.write(1, 0, '')  # Empty first cell
        for col_idx, column_def in enumerate(OUTPUT_COLUMNS, start=1):
            description = column_def[1]
            worksheet.write(1, col_idx, description)

        # Row 2+: Data rows (one per year)
        sorted_years = sorted(parsed_data.keys())

        for row_idx, year in enumerate(sorted_years, start=2):
            # Write year in first column
            worksheet.write(row_idx, 0, str(year))

            year_data = parsed_data[year].get('data', {})

            # Write data for each column
            for col_idx, column_def in enumerate(OUTPUT_COLUMNS, start=1):
                code = column_def[0]
                asset_code = column_def[2]  # Asset code (e.g., 'ILBONDS')
                value_type = column_def[5]  # 'FAIRVALUE' or 'COST'

                # Get value from parsed data
                asset_data = year_data.get(asset_code, {})

                if value_type == 'FAIRVALUE':
                    value = asset_data.get('fair_value')
                elif value_type == 'COST':
                    value = asset_data.get('cost')
                else:
                    value = None

                # Write value
                if value is not None:
                    worksheet.write(row_idx, col_idx, value, number_style)
                else:
                    worksheet.write(row_idx, col_idx, '')

        # Save file
        data_file_path = os.path.join(OUTPUT_DIR, DATA_FILENAME)
        workbook.save(data_file_path)

        logger.info(f'DATA file created: {data_file_path}')
        logger.info(f'  Rows: {len(sorted_years) + 2} (2 headers + {len(sorted_years)} data rows)')
        logger.info(f'  Columns: {len(OUTPUT_COLUMNS) + 1}')

        self.data_file_path = data_file_path
        return data_file_path

    def create_meta_file(self):
        """
        Create META Excel file with metadata for all time series

        Returns:
            Path to created META file
        """
        logger.info('Creating META Excel file')

        # Create workbook and worksheet
        workbook = xlwt.Workbook()
        worksheet = workbook.add_sheet('Metadata')

        # Define metadata columns
        meta_columns = [
            'CODE',
            'DESCRIPTION',
            'FREQUENCY',
            'MULTIPLIER',
            'AGGREGATION_TYPE',
            'UNIT_TYPE',
            'PROVIDER',
            'SOURCE',
            'COLLECTION_METHOD',
            'DATA_TYPE',
            'ASSET_CLASS',
            'METRIC',
            'UNIT',
            'VALUE_TYPE',
        ]

        # Row 0: Column headers
        for col_idx, col_name in enumerate(meta_columns):
            worksheet.write(0, col_idx, col_name)

        # Row 1+: Metadata rows (one per output column)
        for row_idx, column_def in enumerate(OUTPUT_COLUMNS, start=1):
            code = column_def[0]
            description = column_def[1]
            asset_code = column_def[2]
            metric = column_def[3]
            unit = column_def[4]
            value_type = column_def[5]

            # Write metadata
            worksheet.write(row_idx, 0, code)
            worksheet.write(row_idx, 1, description)
            worksheet.write(row_idx, 2, METADATA_DEFAULTS['FREQUENCY'])
            worksheet.write(row_idx, 3, METADATA_DEFAULTS['MULTIPLIER'])
            worksheet.write(row_idx, 4, METADATA_DEFAULTS['AGGREGATION_TYPE'])
            worksheet.write(row_idx, 5, METADATA_DEFAULTS['UNIT_TYPE'])
            worksheet.write(row_idx, 6, METADATA_DEFAULTS['PROVIDER'])
            worksheet.write(row_idx, 7, METADATA_DEFAULTS['SOURCE'])
            worksheet.write(row_idx, 8, METADATA_DEFAULTS['COLLECTION_METHOD'])
            worksheet.write(row_idx, 9, METADATA_DEFAULTS['DATA_TYPE'])
            worksheet.write(row_idx, 10, asset_code)
            worksheet.write(row_idx, 11, metric)
            worksheet.write(row_idx, 12, unit)
            worksheet.write(row_idx, 13, value_type)

        # Save file
        meta_file_path = os.path.join(OUTPUT_DIR, META_FILENAME)
        workbook.save(meta_file_path)

        logger.info(f'META file created: {meta_file_path}')
        logger.info(f'  Rows: {len(OUTPUT_COLUMNS) + 1}')
        logger.info(f'  Columns: {len(meta_columns)}')

        self.meta_file_path = meta_file_path
        return meta_file_path

    def create_zip_archive(self):
        """
        Create ZIP archive containing DATA and META files

        Returns:
            Path to created ZIP file
        """
        if not self.data_file_path or not self.meta_file_path:
            logger.error('Cannot create ZIP: DATA or META file not created')
            return None

        logger.info('Creating ZIP archive')

        zip_file_path = os.path.join(OUTPUT_DIR, ZIP_FILENAME)

        with zipfile.ZipFile(zip_file_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # Add DATA file
            zipf.write(self.data_file_path, os.path.basename(self.data_file_path))
            logger.debug(f'Added to ZIP: {os.path.basename(self.data_file_path)}')

            # Add META file
            zipf.write(self.meta_file_path, os.path.basename(self.meta_file_path))
            logger.debug(f'Added to ZIP: {os.path.basename(self.meta_file_path)}')

        logger.info(f'ZIP archive created: {zip_file_path}')

        self.zip_file_path = zip_file_path
        return zip_file_path

    def copy_to_latest_folder(self):
        """
        Copy generated files to 'latest' folder for persistent access

        Returns:
            Dictionary with paths to copied files
        """
        logger.info('Copying files to latest folder')

        copied_files = {}

        # Ensure latest folder exists
        os.makedirs(LATEST_OUTPUT_DIR, exist_ok=True)

        # Copy DATA file
        if self.data_file_path and os.path.exists(self.data_file_path):
            latest_data = os.path.join(LATEST_OUTPUT_DIR, f'{OUTPUT_FILE_PREFIX}_{DATA_FILE_SUFFIX}_latest.xls')
            shutil.copy2(self.data_file_path, latest_data)
            copied_files['data'] = latest_data
            logger.debug(f'Copied DATA to: {latest_data}')

        # Copy META file
        if self.meta_file_path and os.path.exists(self.meta_file_path):
            latest_meta = os.path.join(LATEST_OUTPUT_DIR, f'{OUTPUT_FILE_PREFIX}_{META_FILE_SUFFIX}_latest.xls')
            shutil.copy2(self.meta_file_path, latest_meta)
            copied_files['meta'] = latest_meta
            logger.debug(f'Copied META to: {latest_meta}')

        # Copy ZIP file
        if self.zip_file_path and os.path.exists(self.zip_file_path):
            latest_zip = os.path.join(LATEST_OUTPUT_DIR, f'{OUTPUT_FILE_PREFIX}_latest.zip')
            shutil.copy2(self.zip_file_path, latest_zip)
            copied_files['zip'] = latest_zip
            logger.debug(f'Copied ZIP to: {latest_zip}')

        logger.info(f'Copied {len(copied_files)} file(s) to latest folder')

        return copied_files

    def generate_files(self, parsed_data):
        """
        Generate all output files (DATA, META, ZIP) and copy to latest folder

        Args:
            parsed_data: Dictionary mapping year to extracted data

        Returns:
            Dictionary with paths to all created files
        """
        logger.info('=' * 80)
        logger.info('Starting file generation')
        logger.info('=' * 80)

        try:
            # Create DATA file
            data_path = self.create_data_file(parsed_data)

            # Create META file
            meta_path = self.create_meta_file()

            # Create ZIP archive
            zip_path = self.create_zip_archive()

            # Copy to latest folder
            latest_files = self.copy_to_latest_folder()

            result = {
                'data_file': data_path,
                'meta_file': meta_path,
                'zip_file': zip_path,
                'latest_files': latest_files
            }

            logger.info('=' * 80)
            logger.info('File generation completed successfully')
            logger.info('=' * 80)

            return result

        except Exception as e:
            logger.error(f'File generation failed: {e}', exc_info=True)
            raise


def main():
    """Main entry point for standalone testing"""
    # Test with sample data
    test_data = {
        2024: {
            'year': 2024,
            'file_path': 'test.pdf',
            'data': {
                'ILBONDS': {'fair_value': 4718.0, 'cost': 4459.0},
                'DOMESTICNOMINALGOVERNMENTBONDS': {'fair_value': 11259.0, 'cost': 11028.0},
                'CASH': {'fair_value': 10364.0, 'cost': 10366.0},
                'NETINVESTMENTASSETS': {'fair_value': 142046.0, 'cost': 124318.0},
            }
        },
        2023: {
            'year': 2023,
            'file_path': 'test.pdf',
            'data': {
                'ILBONDS': {'fair_value': 3332.0, 'cost': 3187.0},
                'DOMESTICNOMINALGOVERNMENTBONDS': {'fair_value': 9367.0, 'cost': 9230.0},
                'CASH': {'fair_value': 18457.0, 'cost': 18477.0},
                'NETINVESTMENTASSETS': {'fair_value': 132461.0, 'cost': 120871.0},
            }
        }
    }

    generator = FileGenerator()
    result = generator.generate_files(test_data)

    print('\n' + '=' * 80)
    print('FILE GENERATION TEST')
    print('=' * 80)
    print(f"\nGenerated files:")
    print(f"  DATA: {result['data_file']}")
    print(f"  META: {result['meta_file']}")
    print(f"  ZIP:  {result['zip_file']}")
    print(f"\nLatest folder files:")
    for file_type, file_path in result['latest_files'].items():
        print(f"  {file_type.upper()}: {file_path}")

    return result


if __name__ == '__main__':
    main()
