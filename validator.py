"""
Data validator for OMERS extracted data
Provides context-aware validation without modifying parsing logic
"""
from logger_setup import get_logger

logger = get_logger(__name__)


class DataValidator:
    """Validates extracted data for consistency and quality"""

    def __init__(self, validation_rules):
        """
        Initialize validator with rules from config

        Args:
            validation_rules: Dictionary of validation rules from config
        """
        self.rules = validation_rules
        self.warnings = []
        self.errors = []

    def validate(self, data, year):
        """
        Run all validation checks on extracted data

        Args:
            data: Dictionary of extracted asset values
            year: Year being validated

        Returns:
            Dictionary with validation results
        """
        logger.info(f'Running validation checks for year {year}')

        self.warnings = []
        self.errors = []

        # Run all validation check types
        self._validate_sum_checks(data)
        self._validate_range_checks(data)
        self._validate_ratio_checks(data)

        # Log results
        total_checks = len(self.warnings) + len(self.errors)
        if self.errors:
            logger.error(f'Validation found {len(self.errors)} errors for {year}')
            for error in self.errors:
                logger.error(f'  - {error}')
        if self.warnings:
            logger.warning(f'Validation found {len(self.warnings)} warnings for {year}')
            for warning in self.warnings:
                logger.warning(f'  - {warning}')
        if not self.errors and not self.warnings:
            logger.info(f'All validation checks passed for {year}')

        return {
            'passed': len(self.errors) == 0,
            'warnings': self.warnings,
            'errors': self.errors,
            'total_checks': total_checks
        }

    def _validate_sum_checks(self, data):
        """Validate that parent fields equal sum of children"""
        if 'sum_checks' not in self.rules:
            return

        for rule in self.rules['sum_checks']:
            parent = rule['parent']
            children = rule['children']
            tolerance = rule.get('tolerance', 1.0)

            parent_val = data.get(parent, {}).get('fair_value', 0)
            children_sum = sum(data.get(child, {}).get('fair_value', 0) for child in children)

            diff = abs(parent_val - children_sum)

            if diff > tolerance:
                msg = (f"{rule['name']}: {parent}={parent_val:.1f} but "
                       f"children sum={children_sum:.1f} (diff={diff:.1f})")
                self.errors.append(msg)

    def _validate_range_checks(self, data):
        """Validate that fields are within expected ranges"""
        if 'range_checks' not in self.rules:
            return

        for rule in self.rules['range_checks']:
            field = rule['field']
            field_val = data.get(field, {}).get('fair_value', 0)

            if 'min_percent' in rule:
                # Percentage check
                total_field = rule['total_field']
                total_val = data.get(total_field, {}).get('fair_value', 1)
                percent = (field_val / total_val * 100) if total_val > 0 else 0

                if not (rule['min_percent'] <= percent <= rule['max_percent']):
                    msg = (f"{rule['name']}: {field}={percent:.1f}% of total "
                           f"(expected {rule['min_percent']}-{rule['max_percent']}%)")
                    self.warnings.append(msg)
            else:
                # Absolute range check
                if not (rule['min'] <= field_val <= rule['max']):
                    msg = (f"{rule['name']}: {field}={field_val:.1f} "
                           f"(expected {rule['min']}-{rule['max']})")
                    self.errors.append(msg)

    def _validate_ratio_checks(self, data):
        """Validate ratios between fields"""
        if 'ratio_checks' not in self.rules:
            return

        for rule in self.rules['ratio_checks']:
            field1 = rule['field1']
            field2 = rule['field2']

            val1 = data.get(field1, {}).get('fair_value', 0)
            val2 = data.get(field2, {}).get('fair_value', 0)

            if val1 > 0:
                ratio = val2 / val1
                if ratio > rule['max_ratio']:
                    msg = (f"{rule['name']}: {field2}/{field1}={ratio:.1f}x "
                           f"(max expected {rule['max_ratio']}x) - possible data swap?")
                    self.warnings.append(msg)
