# CANF OMERS RunBook

Automated pipeline for extracting investment data from OMERS annual report PDFs and generating structured Excel files.

## Overview

This pipeline automates the extraction of OMERS (Ontario Municipal Employees Retirement System) investment data from annual report PDFs, parsing the "Investments at Fair Value and Cost" table, and generating standardized Excel output files.

### Key Features

- **Automated PDF Download**: Scrapes OMERS website for annual reports
- **Intelligent Parsing**: Extracts investment data from complex PDF tables
- **Config-Driven Section Detection**: Adaptable to PDF format changes across years
- **Context-Aware Validation**: Automatic quality checks detect data extraction errors
- **Excel Generation**: Creates standardized output files with metadata
- **Multi-Year Support**: Processes historical reports (2020-2024+)

## Quick Start

### Prerequisites

```bash
pip install -r requirements.txt
```

### Basic Usage

```bash
# Run the complete pipeline (download → parse → generate)
python orchestrator.py
```

### Configuration

Edit `config.py` to customize:

```python
# Target specific year
TARGET_YEAR = 2024  # or None for latest

# Process all available years
PROCESS_ALL_YEARS = False

# Enable data validation (recommended)
ENABLE_VALIDATION = True
VALIDATION_MODE = 'warn'  # 'warn' or 'strict'
```

## Architecture

### Pipeline Phases

**Phase 1: Download PDFs**
- Scrapes OMERS website using Selenium
- Downloads annual reports for target year(s)
- Saves to `downloads/[timestamp]/[year]/` folders

**Phase 2: Parse PDFs**
- Locates "Investments at Fair Value and Cost" table
- Extracts data using config-driven pattern matching
- Returns structured data for current and previous year

**Phase 2.5: Validate Data** (Optional)
- Runs context-aware quality checks
- Validates sum relationships (e.g., EQUITIES = DOMESTICEQUITIES + FOREIGNEQUITIES)
- Checks data ranges and ratios
- Warns but doesn't stop pipeline

**Phase 3: Generate Output**
- Creates Excel files (DATA + META)
- Generates ZIP archive
- Copies to `output/latest/` folder

### File Structure

```
CANF_OMERS_RunBook/
├── config.py              # Central configuration
├── orchestrator.py        # Main pipeline coordinator
├── scraper.py            # PDF download module
├── parser.py             # PDF parsing module
├── validator.py          # Data validation module (new)
├── file_generator.py     # Excel generation module
├── logger_setup.py       # Logging configuration
├── requirements.txt      # Python dependencies
├── README.md            # This file
├── bin/                 # Test/debug scripts (archived)
├── downloads/           # Downloaded PDFs
├── output/              # Generated Excel files
└── project_information/ # Expected data samples
```

## Key Improvements (2024)

### 1. Config-Driven Section Detection

**Problem**: Hard-coded patterns broke when PDF formats changed between years
- 2022: "Private Equity (i)" (singular)
- 2024: "Private Equities (ii)" (plural)

**Solution**: Section patterns moved to `config.py`:

```python
PDF_SECTION_PATTERNS = {
    'Public Equities': {
        'patterns': ['Public Equities', 'Public Equity', 'Equities'],
        'exclude': ['Total', 'Private'],
        'flags': {'in_public_equities': True},
    },
    'Private Equities': {
        'patterns': ['Private Equit'],  # Matches both singular/plural
        'exclude': [],
        'flags': {'in_public_equities': False},
    },
    # ... more sections
}
```

**Benefit**: Future terminology changes = config update only, no code changes

### 2. Context-Aware Validation

**Problem**: Data extraction errors went undetected until manual review

**Solution**: Automatic validation with 3 check types:

```python
VALIDATION_RULES = {
    'sum_checks': [
        # Parent must equal sum of children
        {'parent': 'EQUITIES', 'children': ['DOMESTICEQUITIES', 'FOREIGNEQUITIES']}
    ],
    'range_checks': [
        # Total assets should be $100B-$500B
        {'field': 'TOTAL', 'min': 100000, 'max': 500000}
    ],
    'ratio_checks': [
        # Foreign/Domestic ratio shouldn't exceed 20x
        {'field1': 'DOMESTICEQUITIES', 'field2': 'FOREIGNEQUITIES', 'max_ratio': 20}
    ]
}
```

**Benefit**: Catches parsing errors automatically, even with new PDF formats

## Configuration Reference

### Runtime Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `TARGET_YEAR` | 2024 | Year to process (None = latest) |
| `PROCESS_ALL_YEARS` | False | Process all available years |
| `ENABLE_VALIDATION` | True | Enable data quality checks |
| `VALIDATION_MODE` | 'warn' | 'warn' = log warnings, 'strict' = fail on errors |

### PDF Patterns

**Asset Mappings**: Define text patterns for each asset class
```python
PDF_ASSET_MAPPINGS = {
    'DOMESTICEQUITIES': ['Canadian public equities', 'Canadian Public Equities'],
    # ... more mappings
}
```

**Section Patterns**: Define section headers and detection logic
```python
PDF_SECTION_PATTERNS = {
    'Public Equities': {
        'patterns': [...],    # Text to match
        'exclude': [...],     # Text that disqualifies match
        'flags': {...}        # Section-specific flags
    }
}
```

### Validation Rules

**Sum Checks**: Verify parent = sum of children
```python
{'parent': 'EQUITIES', 'children': ['DOMESTICEQUITIES', 'FOREIGNEQUITIES'], 'tolerance': 1.0}
```

**Range Checks**: Verify values within expected bounds
```python
{'field': 'TOTAL', 'min': 100000, 'max': 500000}
```

**Ratio Checks**: Detect suspicious value relationships
```python
{'field1': 'DOMESTICEQUITIES', 'field2': 'FOREIGNEQUITIES', 'max_ratio': 20}
```

## Output Format

### DATA File (CANF_OMERS_DATA_[timestamp].xls)

**Structure**: GROUPED format
- Columns 1-27: Fair Value (all asset classes)
- Columns 28-54: Cost (all asset classes)
- Row 1: Column headers
- Row 2+: Year data (one row per year)

**Asset Classes Extracted**:
- Fixed Income: IL Bonds, Domestic/Foreign Nominal Bonds, Private Debt
- Equities: Domestic/Foreign Public Equities, Private Equity
- Real Assets: Infrastructure, Real Estate
- Short-Term: Cash and deposits
- Investment-Related: Assets and Liabilities
- Net Investment Assets

### META File (CANF_OMERS_META_[timestamp].xls)

Contains metadata for each column:
- Asset class name
- Data source
- Notes and descriptions

## Troubleshooting

### Common Issues

**1. Permission Denied Error on `output/latest/` files**
- **Cause**: Excel file is open
- **Solution**: Close Excel files before running pipeline

**2. Validation Warnings**
- **Cause**: Data extraction may have issues
- **Solution**: Check logs for specific validation failures
- **Action**: Review PDF manually or update patterns in config.py

**3. "Table not found in PDF"**
- **Cause**: PDF format changed or wrong report type
- **Solution**: Verify PDF contains "Investments at Fair Value and Cost" table

**4. Missing Asset Classes**
- **Cause**: New asset class added or terminology changed
- **Solution**: Add new mappings to `PDF_ASSET_MAPPINGS` in config.py

### Debug Mode

Enable verbose logging:
```python
DEBUG_MODE = True  # in config.py
```

Check logs in `logs/` folder for detailed execution trace.

## Testing

Test scripts are archived in `bin/` folder:

```bash
# Test validation on sample data
python bin/test_validation_integration.py

# Test buggy vs correct data
python bin/test_buggy_data.py

# Test section detection
python bin/test_all_years.py
```

## Future-Proofing

### When 2025 Report is Released

1. **Run pipeline normally**:
   ```bash
   python orchestrator.py
   ```

2. **Check validation output**:
   - If all checks pass → Done! ✓
   - If checks fail → See error messages for what to update

3. **Common updates needed**:
   - New asset class: Add to `PDF_ASSET_MAPPINGS`
   - Terminology change: Update patterns in `PDF_ASSET_MAPPINGS`
   - Section restructure: Update `PDF_SECTION_PATTERNS`

### Adapting to Changes

**Scenario A: New wording** ("Domestic" instead of "Canadian")
```python
# config.py
'DOMESTICEQUITIES': [
    'Canadian public equities',
    'Domestic public equities',  # Add new pattern
]
```

**Scenario B: New asset class** ("Digital Assets")
```python
# config.py - Add to PDF_ASSET_MAPPINGS
'DIGITALASSETS': ['Digital Assets', 'Cryptocurrency Holdings']

# config.py - Add to OUTPUT_COLUMNS
OUTPUT_COLUMNS.insert(17, 'DIGITALASSETS')
```

**Scenario C: New section** ("Sustainable Investments")
```python
# config.py
PDF_SECTION_PATTERNS['Sustainable Investments'] = {
    'patterns': ['Sustainable Investments', 'ESG Investments'],
    'exclude': ['Total'],
}
```

## Contributing

### Code Style
- Follow existing patterns in codebase
- Add new patterns to `config.py`, not hard-coded in logic
- Test changes with historical data (2022, 2023, 2024)

### Adding Features
1. Keep changes backward compatible
2. Add configuration options to `config.py`
3. Update this README
4. Test with multiple years

## License

Internal use - CANF project

## Contact

For questions or issues, refer to project documentation or check logs in `logs/` folder.

---

**Last Updated**: December 2024
**Tested Years**: 2022, 2023, 2024
**Python Version**: 3.11+
