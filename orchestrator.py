"""
Main orchestrator for CANF_OMERS_RunBook
Coordinates the complete workflow: Download → Parse → Generate
"""

import sys
from scraper import OMERSScraper
from parser import OMERSParser
from file_generator import FileGenerator
from validator import DataValidator
from logger_setup import get_logger
from config import CONTINUE_ON_ERROR, ENABLE_VALIDATION, VALIDATION_MODE, VALIDATION_RULES

logger = get_logger(__name__)


class RunbookOrchestrator:
    """Main orchestrator for the OMERS runbook workflow"""

    def __init__(self):
        """Initialize the orchestrator"""
        self.scraper = OMERSScraper()
        self.parser = OMERSParser()
        self.generator = FileGenerator()
        self.validator = DataValidator(VALIDATION_RULES) if ENABLE_VALIDATION else None

        self.downloaded_reports = []
        self.parsed_data = {}
        self.generated_files = {}
        self.validation_results = {}

    def run_download_phase(self):
        """
        Phase 1: Download PDFs from website

        Returns:
            Boolean indicating success
        """
        logger.info('')
        logger.info('=' * 80)
        logger.info('PHASE 1: DOWNLOAD PDFs')
        logger.info('=' * 80)

        try:
            reports = self.scraper.run()

            if not reports:
                logger.error('No reports downloaded')
                return False

            self.downloaded_reports = reports
            logger.info(f'Successfully downloaded {len(reports)} report(s)')
            return True

        except Exception as e:
            logger.error(f'Download phase failed: {e}', exc_info=True)
            return False

    def run_parse_phase(self):
        """
        Phase 2: Parse PDFs and extract data

        Returns:
            Boolean indicating success
        """
        logger.info('')
        logger.info('=' * 80)
        logger.info('PHASE 2: PARSE PDFs')
        logger.info('=' * 80)

        if not self.downloaded_reports:
            logger.error('No reports to parse')
            return False

        success_count = 0
        fail_count = 0

        for report_info in self.downloaded_reports:
            year = report_info.get('year')
            file_path = report_info.get('file_path')

            try:
                results = self.parser.parse_pdf(file_path, year)

                if results:
                    # Parser now returns data for both current and previous year
                    for result_year, result_data in results.items():
                        self.parsed_data[result_year] = result_data
                    success_count += 1
                else:
                    logger.warning(f'Failed to parse {year} report')
                    fail_count += 1

            except Exception as e:
                logger.error(f'Error parsing {year} report: {e}', exc_info=True)
                fail_count += 1

                if not CONTINUE_ON_ERROR:
                    return False

        logger.info(f'Parse phase completed: {success_count} success, {fail_count} failed')

        if success_count == 0:
            logger.error('No reports successfully parsed')
            return False

        # Run validation if enabled (non-blocking)
        if ENABLE_VALIDATION:
            self.run_validation_phase()

        return True

    def run_validation_phase(self):
        """
        Phase 2.5: Validate extracted data (optional, non-blocking)

        Returns:
            None (validation results are logged but don't affect workflow)
        """
        if not self.validator:
            return

        logger.info('')
        logger.info('=' * 80)
        logger.info('PHASE 2.5: VALIDATE EXTRACTED DATA')
        logger.info('=' * 80)

        for year, data in self.parsed_data.items():
            try:
                result = self.validator.validate(data, year)
                self.validation_results[year] = result

                if result['passed']:
                    logger.info(f'{year}: All validation checks passed ✓')
                else:
                    if VALIDATION_MODE == 'strict':
                        logger.error(f'{year}: Validation failed with {len(result["errors"])} errors')
                    else:
                        logger.warning(f'{year}: Validation warnings detected (continuing in warn mode)')

            except Exception as e:
                logger.error(f'Validation error for {year}: {e}', exc_info=True)

        logger.info('Validation phase completed')

    def run_generate_phase(self):
        """
        Phase 3: Generate Excel output files

        Returns:
            Boolean indicating success
        """
        logger.info('')
        logger.info('=' * 80)
        logger.info('PHASE 3: GENERATE OUTPUT FILES')
        logger.info('=' * 80)

        if not self.parsed_data:
            logger.error('No data to generate')
            return False

        try:
            result = self.generator.generate_files(self.parsed_data)

            if result:
                self.generated_files = result
                return True
            else:
                logger.error('File generation failed')
                return False

        except Exception as e:
            logger.error(f'Generate phase failed: {e}', exc_info=True)
            return False

    def run(self):
        """
        Execute the complete workflow: Download → Parse → Generate

        Returns:
            Exit code (0 for success, 1 for failure)
        """
        logger.info('')
        logger.info('=' * 80)
        logger.info('CANF_OMERS RUNBOOK - START')
        logger.info('=' * 80)

        # Phase 1: Download
        if not self.run_download_phase():
            logger.error('Workflow failed at Download phase')
            self.print_summary(success=False)
            return 1

        # Phase 2: Parse
        if not self.run_parse_phase():
            logger.error('Workflow failed at Parse phase')
            self.print_summary(success=False)
            return 1

        # Phase 3: Generate
        if not self.run_generate_phase():
            logger.error('Workflow failed at Generate phase')
            self.print_summary(success=False)
            return 1

        # Success
        logger.info('')
        logger.info('=' * 80)
        logger.info('CANF_OMERS RUNBOOK - COMPLETED SUCCESSFULLY')
        logger.info('=' * 80)

        self.print_summary(success=True)

        return 0

    def print_summary(self, success):
        """
        Print workflow summary

        Args:
            success: Boolean indicating if workflow succeeded
        """
        print('\n' + '=' * 80)
        print('WORKFLOW SUMMARY')
        print('=' * 80)

        if success:
            print('\n[OK] Status: SUCCESSFUL\n')

            print(f'Downloaded Reports: {len(self.downloaded_reports)}')
            for report in self.downloaded_reports:
                print(f"  - {report['year']}: {report['title']}")

            print(f'\nParsed Data: {len(self.parsed_data)} year(s)')
            for year in sorted(self.parsed_data.keys()):
                data_count = len(self.parsed_data[year]['data'])
                print(f"  - {year}: {data_count} asset classes")

            print('\nGenerated Files:')
            if self.generated_files:
                print(f"  DATA: {self.generated_files['data_file']}")
                print(f"  META: {self.generated_files['meta_file']}")
                print(f"  ZIP:  {self.generated_files['zip_file']}")

                if self.generated_files.get('latest_files'):
                    print('\n  Latest folder:')
                    for file_type, file_path in self.generated_files['latest_files'].items():
                        print(f"    {file_type.upper()}: {file_path}")

        else:
            print('\n[ERROR] Status: FAILED\n')
            print(f'Downloaded Reports: {len(self.downloaded_reports)}')
            print(f'Parsed Data: {len(self.parsed_data)} year(s)')
            print('See logs for error details')

        print('=' * 80)


def main():
    """Main entry point"""
    orchestrator = RunbookOrchestrator()

    try:
        exit_code = orchestrator.run()
        sys.exit(exit_code)

    except KeyboardInterrupt:
        logger.info('Workflow interrupted by user')
        print('\n\nWorkflow interrupted by user')
        sys.exit(1)

    except Exception as e:
        logger.error(f'Unexpected error: {e}', exc_info=True)
        print(f'\n\nUnexpected error: {e}')
        sys.exit(1)


if __name__ == '__main__':
    main()
