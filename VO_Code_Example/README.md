# ServiceNow-Qualys Vulnerability Remediation Platform

An Agentic AI & ML Architecture for automated vulnerability remediation using ServiceNow and Qualys integration.

## Architecture Overview

This platform implements a multi-agent system with ML models to automate vulnerability remediation:

1. **Ingestion Agent** - Pulls vulnerability data from ServiceNow/Qualys
2. **Classification Agent** - Identifies new vs existing vulnerabilities
3. **Risk Assessment Agent** - ML-based risk scoring and urgent risk detection
4. **Solution Detection Agent** - Checks for known solutions
5. **ML Solution Prediction Agent** - Predicts solutions when none exist
6. **Consolidation Agent** - Merges vulnerabilities for analysis
7. **Blocker Detection Agent** - ML-based blocker prediction
8. **Remediation Orchestrator Agent** - Manages remediation lifecycle
9. **Validation Agent** - Validates remediation success

## ML Models

- **Risk Scoring Model** - Gradient Boosted Trees for risk prioritization (0-100)
- **Solution Prediction Model** - Random Forest for multi-class solution classification
- **Blocker Prediction Model** - Random Forest for binary blocker classification

## Setup

### Prerequisites

- Python 3.9+ (see [SETUP_GUIDE.md](SETUP_GUIDE.md) if you get "Python was not found" error)
- SQL Server (2017+)
- ODBC Driver 17 for SQL Server

### Installation

1. **Install Python** (if not already installed):
   - Download from https://www.python.org/downloads/
   - **Important:** Check "Add Python to PATH" during installation
   - See [SETUP_GUIDE.md](SETUP_GUIDE.md) for detailed instructions

2. **Verify Python installation:**
   ```bash
   python --version
   pip --version
   ```

3. **Install dependencies:**
   
   **Windows:**
   ```bash
   scripts\install_dependencies.bat
   ```
   
   **Linux/Mac:**
   ```bash
   bash scripts/install_dependencies.sh
   ```
   
   **Or manually:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Check setup:**
   ```bash
   python scripts/check_setup.py
   ```

3. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. Initialize database:
```bash
python main.py --init-db
```

## Usage

### Run Application from Ingestion to End

**With sample data (no ServiceNow):** one command runs the full pipeline (ingestion → classification → risk → solution detection → ML solution → consolidation → blocker → remediation → validation):

```bash
# 1. Initialize database (once)
python main.py --init-db

# 2. Run full flow with sample data
python scripts/run_full_flow_test.py
```

**Windows one-click:** double-click `run_full_flow.bat` (or run it from Command Prompt).

**With ServiceNow (production):** set `SERVICENOW_URL` and `SERVICENOW_TOKEN` in `.env`, then:

```bash
python main.py --init-db
python main.py --run-flow
```

See **[RUN_GUIDE.md](RUN_GUIDE.md)** for step-by-step instructions and options.

### Test with Sample Data

Before connecting to ServiceNow, you can test with sample data:

```bash
# Test ingestion only
python scripts/test_with_sample_data.py

# Run complete flow test with sample data
python scripts/run_full_flow_test.py
```

### Train ML Models

Train models using sample training data:

```bash
python scripts/train_models.py --all \
    --risk-data sample_data/training_risk_data.csv \
    --solution-data sample_data/training_solution_data.csv \
    --blocker-data sample_data/training_blocker_data.csv
```

### Run Complete Flow (with ServiceNow)

```bash
python main.py --run-flow \
    --servicenow-url https://your-instance.service-now.com \
    --servicenow-token your_token
```

### Environment Variables

Set these in `.env` or pass as command-line arguments:

- `SERVICENOW_URL` - ServiceNow instance URL
- `SERVICENOW_TOKEN` - ServiceNow API token
- `DB_SERVER` - SQL Server hostname
- `DB_NAME` - Database name
- `DB_USER` - Database username
- `DB_PASSWORD` - Database password
- `DB_DRIVER` - ODBC driver name

## Project Structure

```
vuln-ai-platform/
├── agents/              # Agent implementations
│   ├── ingestion_agent.py
│   ├── classification_agent.py
│   ├── risk_agent.py
│   ├── solution_detection_agent.py
│   ├── ml_solution_agent.py
│   ├── consolidation_agent.py
│   ├── blocker_agent.py
│   ├── remediation_agent.py
│   └── validation_agent.py
├── ml/                  # ML models
│   ├── risk_model.py
│   ├── solution_model.py
│   └── blocker_model.py
├── db/                  # Database models and session
│   ├── models.py
│   └── session.py
├── orchestrator/        # LangGraph orchestration
│   └── flow.py
├── scripts/            # Utility scripts
│   ├── train_models.py
│   ├── test_with_sample_data.py
│   └── run_full_flow_test.py
├── sample_data/         # Sample data for testing
│   ├── sample_vulnerabilities.json
│   ├── training_risk_data.csv
│   ├── training_solution_data.csv
│   ├── training_blocker_data.csv
│   └── README.md
├── main.py             # Entry point
├── requirements.txt    # Dependencies
└── README.md
```

## Database Schema

The platform uses SQL Server with the following main tables:

- `vulnerability_records` - Main vulnerability tracking
- `historical_fixes` - ML training data
- `blocker_records` - Detected blockers
- `remediation_logs` - Audit trail
- `unresolved_cases` - Cases requiring manual intervention
- `ml_model_versions` - Model version tracking

## Training ML Models

Models can be trained using historical data:

```python
from ml.risk_model import RiskScoringModel
import pandas as pd

# Load training data
df = pd.read_csv("historical_vulnerabilities.csv")
X = df[['cvss_base_score', 'exploitability', 'internet_facing', 
        'asset_criticality', 'environment']]
y = df['risk_score']

# Train model
model = RiskScoringModel()
model.train(X, y)
model.save("models/risk_model.joblib")
```

## Flow Diagram

The platform follows this flow:

1. **Ingestion** → Pull from ServiceNow
2. **Classification** → New vs Existing
3. **Risk Assessment** → Urgent Risk Filter
4. **Solution Detection** → Check for known solutions
5. **ML Solution Prediction** → Predict if no solution
6. **Consolidation** → Merge vulnerabilities
7. **Blocker Detection** → Identify blockers
8. **Remediation** → Schedule and execute
9. **Validation** → Verify remediation success

## Features

### Must Have (Implemented)
- ✅ ServiceNow/Qualys data ingestion
- ✅ New vs existing classification
- ✅ Urgent risk detection
- ✅ Solution detection
- ✅ ML solution prediction
- ✅ Blocker detection
- ✅ Remediation orchestration
- ✅ Validation

### Should Have (Partially Implemented)
- ✅ Agent-based orchestration (LangGraph)
- ⚠️ Learning from outcomes (requires historical data)
- ⚠️ SLA breach prediction (basic implementation)

### Could Have (Future)
- Auto-generated remediation plans
- Conversational interface

## Troubleshooting

### "Python was not found" Error

This means Python is not installed or not in your PATH. See [SETUP_GUIDE.md](SETUP_GUIDE.md) for detailed solutions.

**Quick fix:**
1. Install Python from https://www.python.org/downloads/
2. Make sure to check "Add Python to PATH" during installation
3. Restart your terminal/command prompt
4. Verify: `python --version`

### Check Your Setup

Run the setup checker:
```bash
python scripts/check_setup.py
```

This will verify:
- Python installation
- Required packages
- Project structure
- Configuration files

## License

[Your License Here]

## Contributing

[Contributing Guidelines]
