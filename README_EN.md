# Three-System Reconciliation Engine for Orders, Billings, and Insurance

Treat the HIS order system, billing system, and medical insurance upload system as three biased narrators, automatically generating a three-system calibration discrepancy table that explains possible reasons for deviations in each system.

## Applicable Departments

- **Information Technology Department**: Interface maintenance, anomaly troubleshooting
- **Medical Insurance Office**: Reconciliation audit, appeal material preparation
- **Medical Affairs Department**: Quality control analysis, rectification follow-up

## Core Features

- Three-system data import (CSV format, supports GBK/UTF-8 encoding)
- Master data mapping management (three-way cross-reference table)
- Time alignment engine (configurable offset correction)
- Amount calibration engine (discount rates, tiered payment handling)
- Four discrepancy detection rules
- HTML/CLI dual-mode report output

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Import order data
python main.py import --type orders data/orders_sample.csv

# Import billing data
python main.py import --type billings data/billings_sample.csv

# Import insurance data
python main.py import --type insurance data/insurance_sample.csv

# Set mapping table
python main.py set-mapping data/mapping_sample.csv

# Run detection
python main.py detect

# Generate HTML report
python main.py report --format html --output output/report.html

# CLI report
python main.py report --format cli
```

## Detection Rules

| Rule | Description | Possible Causes |
|------|-------------|----------------|
| Rule 1 | Order exists in HIS but not uploaded to insurance | Missed upload, audit rejection, not covered by insurance |
| Rule 2 | Billing amount > Insurance recognized amount | Outside coverage scope, tiered payment difference, billing error |
| Rule 3 | Same item has inconsistent amounts across three systems | Item mapping deviation, amount calibration difference |
| Rule 4 | Timestamp difference exceeds threshold | End-of-day settlement time difference, late entry, interface delay |

## Project Structure

```
three-system-reconciliation/
├── src/
│   ├── __init__.py
│   ├── data_models.py      # Data models
│   ├── importer.py         # Data import base class
│   ├── mapper.py           # Master data mapping
│   ├── aligner.py          # Alignment engine
│   ├── detector.py         # Discrepancy detector
│   ├── reporter.py         # Report generation
│   ├── config.py           # Configuration management
│   ├── logger.py           # Logging module
│   └── exceptions.py       # Exception classes
├── data/                   # Sample data
├── templates/              # HTML templates
├── tests/                  # Unit tests
├── docs/                   # Documentation
└── main.py                 # CLI entry point
```

## Data Format

### Order Data (orders)
- patient_id, order_id, order_type, order_time, dept, item_code, item_name

### Billing Data (billings)
- patient_id, order_id, billing_time, item_code, amount, quantity

### Insurance Data (insurance)
- patient_id, settlement_id, upload_time, item_code, insured_amount

### Mapping Table (mapping)
- his_code, billing_code, insurance_code

## Configuration

Time offsets, discount rates, thresholds, etc. can be configured in config.yaml.

## License

MIT