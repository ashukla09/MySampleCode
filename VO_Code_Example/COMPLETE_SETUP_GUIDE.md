# Complete Setup Guide - Vulnerability Remediation Platform

This guide will walk you through setting up the entire application on a new system from scratch.

---

## **PART 1: PREREQUISITES & SYSTEM SETUP**

### **Step 1.1: Install Python 3.12+**

1. Download Python from: https://www.python.org/downloads/
2. During installation, **IMPORTANT**: Check the box "Add Python to PATH"
3. Verify installation by opening Command Prompt and running:
   ```
   python --version
   ```
   Should output: `Python 3.12.x` or higher

---

### **Step 1.2: Install SQL Server LocalDB** *(Required for database)*

#### **Option A: If SQL Server is not installed**

1. Download **SQL Server Express with LocalDB** from:
   - https://www.microsoft.com/en-us/sql-server/sql-server-express
2. Run the installer and select "LocalDB" during installation
3. Complete the installation

#### **Option B: If SQL Server is already installed**

- LocalDB may already be available. Skip to Step 1.3

---

### **Step 1.3: Verify SQL Server LocalDB Connection**

1. Open Command Prompt (Admin)
2. Run:
   ```
   sqllocaldb info
   ```
   Should show available LocalDB instances (showing `MSSQLLocalDB` is fine)

3. If not found, create it:
   ```
   sqllocaldb create MSSQLLocalDB
   sqllocaldb start MSSQLLocalDB
   ```

---

## **PART 2: PROJECT SETUP**

### **Step 2.1: Copy Project to New System**

1. Copy the entire `VulnerabilityOperation` folder to your new system
2. Navigate to the folder in Command Prompt:
   ```
   cd C:\Users\YourUsername\OneDrive\Desktop\VulnerabilityOperation
   ```
   *(Or wherever you placed it)*

---

### **Step 2.2: Create Python Virtual Environment**

Run in Command Prompt (from project directory):

```
python -m venv .venv
```

This creates a `.venv` folder containing isolated Python packages.

---

### **Step 2.3: Activate Virtual Environment**

**For Command Prompt (Windows):**
```
.venv\Scripts\activate
```

**For PowerShell (Windows):**
```
.venv\Scripts\Activate.ps1
```

*Note: After activation, your prompt should show `(.venv)` at the beginning*

---

## **PART 3: INSTALL DEPENDENCIES**

### **Step 3.1: Upgrade pip, setuptools, and wheel**

```
python -m pip install --upgrade pip setuptools wheel
```

---

### **Step 3.2: Install All Project Dependencies**

```
pip install -r requirements.txt
```

This installs all libraries including:
- Flask, Flask-CORS (Web framework)
- SQLAlchemy (Database ORM)
- Pandas, NumPy, Scikit-learn (ML/Data processing)
- PyODBC (SQL Server connection)
- And all other dependencies

**Expected output:**
```
Successfully installed [package names...] (50+ packages)
```

---

### **Step 3.3: Install Flask (if not in requirements.txt)**

```
pip install flask flask-cors
```

---

## **PART 4: DATABASE SETUP**

### **Step 4.1: Start SQL Server LocalDB**

1. Open Command Prompt (Admin)
2. Start the LocalDB instance:
   ```
   sqllocaldb start MSSQLLocalDB
   ```

3. Verify it's running:
   ```
   sqllocaldb info MSSQLLocalDB
   ```
   Should show "State: Running"

---

### **Step 4.2: Verify Database Configuration**

The application uses `db/session.py` which connects to:
- **Server:** `(LocalDB)\MSSQLLocalDB`
- **Database:** `VO`
- **Authentication:** Windows Authentication (no password needed)

No manual database creation needed - the application creates it automatically.

---

### **Step 4.3: Test Database Connection** *(Optional)*

1. Make sure your Virtual Environment is activated
2. Run:
   ```
   python -c "from db.session import init_db; init_db(); print('Database initialized successfully!')"
   ```

   If successful, you'll see:
   ```
   Database initialized successfully!
   ```

---

## **PART 5: RUN THE APPLICATION**

### **Step 5.1: Activate Virtual Environment** *(If not already active)*

```
.venv\Scripts\activate
```

---

### **Step 5.2: Start Flask Application**

```
python app.py
```

You should see output like:
```
WARNING in flask.app: app.run() is not recommended in production. 
Use a production WSGI server instead.
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
```

---

### **Step 5.3: Access the Web Application**

1. Open your web browser
2. Go to: **http://localhost:5000**

You should see the Vulnerability Remediation Dashboard with:
- 8 workflow step buttons
- Real-time statistics
- Interactive charts
- Activity log

---

## **PART 6: USING THE APPLICATION**

### **Step 6.1: Run Full Workflow from UI**

1. Click **Initialize** ← Clears and sets up database
2. Click **Ingest** ← Loads 8 sample vulnerabilities
3. Click **Classify** ← Classifies vulnerabilities
4. Click **Risk Assessment** ← Calculates risk scores
5. Click **Solution Detection** ← Detects security solutions
6. Click **ML Prediction** ← Runs ML model predictions
7. Click **Consolidation** ← Consolidates related vulnerabilities
8. Click **Blockers** ← Detects remediation blockers
   - This also populates: ML Models, Historical Fixes, Remediation Logs, Unresolved Cases

---

### **Step 6.2: View Data Tables**

Click **Data Tables** in navigation bar to view:
- Vulnerabilities (8 records)
- Remediation Logs (35+ records)
- Unresolved Cases (3-4 records)
- Historical Fixes (30 records)
- Blockers (4 records)
- ML Models (3 models with metrics)

### **Step 6.3: Refresh Data**

- Charts and statistics refresh every 5 seconds automatically
- All tables auto-refresh when viewing the Data Tables page

---

## **PART 7: COMMAND-LINE WORKFLOW** *(Alternative to UI)*

If you prefer running the workflow from command line:

1. Activate Virtual Environment:
   ```
   .venv\Scripts\activate
   ```

2. Run full workflow test:
   ```
   python scripts/run_full_flow_test.py
   ```

This will:
- Initialize database
- Load and ingest sample data
- Run all 8 workflow steps
- Populate all database tables
- Display comprehensive summary

---

## **PART 8: VERIFY DATA IN DATABASE** *(Optional - SQL Server Management)*

To verify tables were created and populated:

### **Option A: Using PowerShell (No SSMS needed)**

```powershell
# Connect to LocalDB
sqlcmd -S "(LocalDB)\MSSQLLocalDB"

# Then run these SQL queries:
USE VO;
SELECT COUNT(*) FROM dbo.vulnerability_records;
SELECT COUNT(*) FROM dbo.ml_model_versions;
SELECT COUNT(*) FROM dbo.historical_fixes;
SELECT COUNT(*) FROM dbo.remediation_logs;
SELECT COUNT(*) FROM dbo.unresolved_cases;
SELECT COUNT(*) FROM dbo.blocker_records;
GO
exit
```

### **Option B: Using SQL Server Management Studio (SSMS)**

1. Download SSMS: https://learn.microsoft.com/en-us/sql/ssms/download-sql-server-management-studio-ssms
2. Connect to: `(LocalDB)\MSSQLLocalDB`
3. Browse database `VO` → Tables
4. Right-click each table → "Select Top 1000 Rows"

---

## **PART 9: TROUBLESHOOTING**

### **Issue: "ModuleNotFoundError: No module named 'flask'"**

**Solution:**
```
pip install flask flask-cors
```

---

### **Issue: "Unable to connect to database (LocalDB)"**

**Solution:**
1. Check LocalDB is running:
   ```
   sqllocaldb info MSSQLLocalDB
   ```
2. If stopped, start it:
   ```
   sqllocaldb start MSSQLLocalDB
   ```
3. Verify connection string in `db/session.py` is set to:
   ```python
   DB_TYPE="mssql"
   DB_SERVER="(LocalDB)\MSSQLLocalDB"
   DB_NAME="VO"
   ```

---

### **Issue: "Port 5000 already in use"**

**Solution 1:** Kill process using port 5000
```
netstat -ano | findstr :5000
taskkill /PID <PID> /F
```

**Solution 2:** Run on different port
```
python -c "from app import app; app.run(port=5001)"
```

---

### **Issue: "FileNotFoundError: sample_vulnerabilities.json"**

**Solution:**
- Verify `sample_data/` folder exists with these files:
  - `sample_vulnerabilities.json`
  - `training_solution_data.csv`
  - `training_risk_data.csv`
  - `training_blocker_data.csv`

---

## **PART 10: QUICK REFERENCE COMMANDS**

### **Start Fresh Setup (First Time)**
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install flask flask-cors
python app.py
```

### **Day-to-Day Usage**
```
.venv\Scripts\activate
python app.py
```

Then open: **http://localhost:5000**

### **Run Command-Line Workflow**
```
.venv\Scripts\activate
python scripts/run_full_flow_test.py
```

### **Deactivate Virtual Environment** *(When done)*
```
deactivate
```

---

## **PART 11: PROJECT STRUCTURE**

```
VulnerabilityOperation/
├── app.py                          # Flask web application
├── main.py                         # CLI entry point
├── requirements.txt                # All dependencies
├── COMPLETE_SETUP_GUIDE.md        # This file
│
├── agents/                         # AI/ML agents
│   ├── ingestion_agent.py
│   ├── classification_agent.py
│   ├── risk_agent.py
│   ├── solution_detection_agent.py
│   ├── ml_solution_agent.py
│   ├── consolidation_agent.py
│   ├── blocker_agent.py
│   └── validation_agent.py
│
├── db/                            # Database layer
│   ├── session.py                 # Database connection
│   └── models.py                  # SQLAlchemy models
│
├── ml/                            # Machine Learning models
│   ├── risk_model.py
│   ├── solution_model.py
│   └── blocker_model.py
│
├── orchestrator/                  # Workflow orchestration
│   └── flow.py                    # Full workflow definition
│
├── sample_data/                   # Test data
│   ├── sample_vulnerabilities.json
│   ├── training_risk_data.csv
│   ├── training_solution_data.csv
│   └── training_blocker_data.csv
│
├── scripts/                       # Utility scripts
│   ├── run_full_flow_test.py     # End-to-end test
│   ├── train_models.py            # Train ML models
│   └── check_setup.py             # Verify installation
│
├── templates/                     # HTML templates
│   ├── dashboard.html             # Main UI dashboard
│   └── tables.html                # Data tables view
│
└── static/                        # CSS/JS assets
```

---

## **PART 12: SYSTEM REQUIREMENTS**

| Component | Requirement |
|-----------|------------|
| OS | Windows 10/11 or Windows Server 2019+ |
| Python | 3.12 or higher |
| RAM | Minimum 4GB |
| Disk Space | 2GB (including dependencies) |
| Database | SQL Server LocalDB (free) |
| Browser | Chrome, Firefox, Edge (recent versions) |

---

## **GETTING HELP**

### **Check Application Status**

```
python -c "from app import app; print('Flask app loaded successfully')"
```

### **Verify All Dependencies Installed**

```
pip list
```

Should show 50+ packages installed

### **Test Database Connection**

```
python -c "from db.session import get_db; db=get_db(); print('Database connected!')"
```

---

## **NEXT STEPS AFTER SETUP**

1. ✅ Run the application
2. ✅ Click "Initialize" button on dashboard
3. ✅ Execute workflow steps sequentially
4. ✅ View data in "Data Tables" page
5. ✅ Check database with SQL Server (optional)

---

**Setup Complete! 🎉**

Your Vulnerability Remediation Platform is now ready to use.

For detailed information about each component, see:
- `README.md` - Project overview
- `RUN_GUIDE.md` - Workflow guide
- `SETUP_GUIDE.md` - Original setup notes

