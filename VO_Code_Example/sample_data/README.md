# Sample Data Files

This directory contains sample data files for testing and training the Vulnerability Remediation Platform.

## Files

### `sample_vulnerabilities.json`
Sample ServiceNow vulnerability records in JSON format. This simulates the data structure returned by the ServiceNow API.

**Usage:**
- Test ingestion agent
- Populate database for testing
- Understand data structure

**Fields included:**
- ServiceNow identifiers (sys_id, u_qid, u_cve)
- Asset information (asset_id, asset_name, asset_type, os_platform)
- Vulnerability details (severity, CVSS, port, protocol)
- Risk indicators (internet_facing, criticality, exploitability)
- Timestamps and ownership

### `training_risk_data.csv`
Training data for the Risk Scoring Model.

**Columns:**
- `cvss_base_score` - CVSS base score (0-10)
- `exploitability` - Exploitability level (high/medium/low/critical)
- `internet_facing` - Boolean (True/False)
- `asset_criticality` - Asset criticality (Critical/High/Medium/Low)
- `environment` - Environment type (Production/Non-Production)
- `risk_score` - Target risk score (0-100)

**Usage:**
```bash
python scripts/train_models.py --risk-data sample_data/training_risk_data.csv
```

### `training_solution_data.csv`
Training data for the Solution Prediction Model.

**Columns:**
- `qid` - Qualys ID
- `cve` - CVE identifier
- `vulnerability_category` - Category of vulnerability
- `asset_type` - Type of asset (VM/container/DB/app)
- `os_platform` - Operating system/platform
- `past_fix_type` - Historical fix type used
- `time_to_fix_avg` - Average time to fix in hours
- `cvss_base_score` - CVSS base score
- `solution_type` - Target solution type (patch/config_change/upgrade/compensating_control/exception)

**Usage:**
```bash
python scripts/train_models.py --solution-data sample_data/training_solution_data.csv
```

### `training_blocker_data.csv`
Training data for the Blocker Prediction Model.

**Columns:**
- `owner_mttr_days` - Mean Time To Remediate for owner (days)
- `reopen_count` - Number of times vulnerability was reopened
- `dependency_count` - Number of dependencies
- `days_since_detection` - Days since vulnerability was detected
- `previous_sla_breaches` - Number of previous SLA breaches
- `has_blocker` - Target (True/False)

**Usage:**
```bash
python scripts/train_models.py --blocker-data sample_data/training_blocker_data.csv
```

## Quick Start

### 1. Test Ingestion Only
```bash
python scripts/test_with_sample_data.py
```

### 2. Run Complete Flow Test
```bash
python scripts/run_full_flow_test.py
```

### 3. Train All Models
```bash
python scripts/train_models.py --all \
    --risk-data sample_data/training_risk_data.csv \
    --solution-data sample_data/training_solution_data.csv \
    --blocker-data sample_data/training_blocker_data.csv
```

## Data Format Notes

### ServiceNow Field Mapping
The sample JSON uses ServiceNow field prefixes (`u_`). The ingestion agent normalizes these to internal field names:

- `u_qid` → `qid`
- `u_cve` → `cve`
- `u_asset_id` → `asset_id`
- `u_cvss_base_score` → `cvss_base_score`
- etc.

### Boolean Values
In JSON, booleans are represented as strings (`"true"`/`"false"`). The ingestion agent converts these properly.

### Dates
Dates are in ISO 8601 format: `YYYY-MM-DDTHH:MM:SSZ`

## Customizing Sample Data

You can modify these files to:
- Add more vulnerability records
- Test edge cases (missing fields, null values)
- Simulate different asset types and environments
- Create training datasets from your own historical data

## Notes

- The sample data is for testing purposes only
- Real ServiceNow data may have different field names or structures
- Adjust field mappings in `agents/ingestion_agent.py` if your ServiceNow instance uses different fields
- Training data should ideally contain 100+ samples per class for good model performance
