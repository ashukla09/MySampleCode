# How to Run the Application (Data Ingestion to End)

This guide explains how to run the full vulnerability remediation flow from data ingestion through validation.

---

## Prerequisites

1. **Python 3.9+** installed and in PATH
2. **Dependencies** installed: `pip install -r requirements.txt`
3. **Database**: Either SQL Server (for production) or SQLite (see below for testing without SQL Server)

---

## Option A: Run with Sample Data (No ServiceNow, No SQL Server)

Use this to run the **entire flow** using the included sample JSON file. No ServiceNow or SQL Server needed.

### Step 1: Configure for SQLite (optional, for quick test)

If you don't have SQL Server yet, you can use SQLite for testing. Create a `.env` file:

```bash
copy .env.example .env
```

Then edit `.env` and set (or add):

```
# Use SQLite for testing (no SQL Server required)
DB_USE_SQLITE=true
```

**Note:** The current code uses SQL Server by default. If you want SQLite support, the project would need a small change to `db/session.py`. For now, **use Option A with SQL Server** or see "Quick Test Without Database" below.

### Step 2: Initialize database

```bash
python main.py --init-db
```

### Step 3: Run the full flow with sample data

```bash
python scripts/run_full_flow_test.py
```

This single script will:

1. **Initialize database** (if needed)
2. **Ingest** – Load 8 sample vulnerabilities from `sample_data/sample_vulnerabilities.json`
3. **Classify** – Mark each as new or existing
4. **Risk assess** – Compute risk scores and urgent risk
5. **Solution detection** – Check for known solutions
6. **ML solution prediction** – Predict solution type where none found
7. **Consolidation** – Group by asset/owner
8. **Blocker detection** – Detect blockers
9. **Remediation** – (Scheduling; execution is manual)
10. **Validation** – (Runs for records in remediation)

At the end you’ll see a summary (e.g. total vulnerabilities, by status, urgent count, blocker count).

---

## Option B: Run with ServiceNow (Production)

Use this when you have a real ServiceNow instance and want to ingest from it.

### Step 1: Configure environment

```bash
copy .env.example .env
```

Edit `.env` and set:

```
SERVICENOW_URL=https://your-instance.service-now.com
SERVICENOW_TOKEN=your_api_token_here

DB_SERVER=your-sql-server-host
DB_NAME=vulnerability_db
DB_USER=your_user
DB_PASSWORD=your_password
DB_DRIVER=ODBC Driver 17 for SQL Server
```

### Step 2: Initialize database

```bash
python main.py --init-db
```

### Step 3: Run the full flow (ingestion → validation)

```bash
python main.py --run-flow
```

Or with explicit parameters:

```bash
python main.py --run-flow ^
  --servicenow-url https://your-instance.service-now.com ^
  --servicenow-token your_token
```

This runs the **orchestrator**, which:

1. **Ingestion** – Fetches vulnerabilities from ServiceNow API
2. **Classification** – New vs existing
3. **Risk assessment** – Urgent risk + risk score
4. **Solution detection** – Known solutions
5. **ML solution prediction** – When no solution
6. **Consolidation** – Merge by asset/owner
7. **Blocker detection** – Identify blockers
8. **Remediation** – Schedule and track
9. **Validation** – Rescan and update ServiceNow

---

## Flow Summary (What Runs in Order)

| Step | Agent | What it does |
|------|--------|----------------|
| 1 | Ingestion | Pull data from ServiceNow (or load sample JSON) |
| 2 | Classification | New vs existing (fingerprint) |
| 3 | Risk assessment | Urgent risk + ML risk score |
| 4 | Solution detection | Qualys KB + historical fixes |
| 5 | ML solution | Predict solution when none found |
| 6 | Consolidation | Group by asset/owner |
| 7 | Blocker detection | Detect blockers |
| 8 | Remediation | Schedule and track remediation |
| 9 | Validation | Validate fixes, update ServiceNow |

---

## One-Command Run (Sample Data)

From the project root:

```bash
python scripts/run_full_flow_test.py
```

That’s the single command to run from ingestion to end when using sample data.

---

## Optional: Train ML Models First

For better predictions, you can train models before running the flow:

```bash
python scripts/train_models.py --all ^
  --risk-data sample_data/training_risk_data.csv ^
  --solution-data sample_data/training_solution_data.csv ^
  --blocker-data sample_data/training_blocker_data.csv
```

Then run the flow as above. If models aren’t trained, the agents use built-in rule-based fallbacks.

---

## Troubleshooting

- **"Python was not found"** – See [SETUP_GUIDE.md](SETUP_GUIDE.md).
- **Database connection errors** – Check `.env` (DB_SERVER, DB_NAME, DB_USER, DB_PASSWORD, DB_DRIVER).
- **ServiceNow errors** – Check SERVICENOW_URL and SERVICENOW_TOKEN and API permissions.
- **No data in flow** – For ServiceNow, ensure the instance returns data for the table/query used by the ingestion agent.

---

## Quick Reference

| Goal | Command |
|------|--------|
| Init DB | `python main.py --init-db` |
| Full flow with sample data | `python scripts/run_full_flow_test.py` |
| Full flow with ServiceNow | `python main.py --run-flow` |
| Ingest sample only | `python scripts/test_with_sample_data.py` |
| Check setup | `python scripts/check_setup.py` |
| Train all models | `python scripts/train_models.py --all --risk-data sample_data/training_risk_data.csv --solution-data sample_data/training_solution_data.csv --blocker-data sample_data/training_blocker_data.csv` |
