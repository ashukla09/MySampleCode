# Setup Checklist - Vulnerability Remediation Platform

Print this page and check off as you complete each step!

---

## **PHASE 1: SYSTEM PREREQUISITES** *(One-time)*

### Windows System Setup
- [ ] Windows 10/11 with Admin access
- [ ] Internet connection available

### Python Installation
- [ ] Download Python 3.12+ from https://www.python.org/downloads/
- [ ] Run installer
- [ ] **✓ CHECK: "Add Python to PATH"** during installation
- [ ] Restart computer
- [ ] Open Command Prompt and verify:
  ```
  python --version
  ```
  Shows: `Python 3.12.x` or higher ✓

### SQL Server LocalDB
- [ ] Download SQL Server Express with LocalDB
  - Link: https://www.microsoft.com/en-us/sql-server/sql-server-express
- [ ] Run installer
- [ ] Select: "LocalDB" option during setup
- [ ] Complete installation
- [ ] Restart computer if prompted
- [ ] Open Command Prompt (Admin) and verify:
  ```
  sqllocaldb start MSSQLLocalDB
  sqllocaldb info MSSQLLocalDB
  ```
  Shows: "State: Running" ✓

---

## **PHASE 2: PROJECT SETUP** *(First Time Only)*

### Project Copy
- [ ] Copy `VulnerabilityOperation` folder to your system
  - Recommended location: `C:\Users\YourUsername\Desktop\`
- [ ] Navigate in Command Prompt to project folder:
  ```
  cd C:\Users\YourUsername\Desktop\VulnerabilityOperation
  ```

### Virtual Environment
- [ ] Create Python virtual environment:
  ```
  python -m venv .venv
  ```
- [ ] Activate virtual environment:
  ```
  .venv\Scripts\activate
  ```
- [ ] Verify activated (prompt shows `(.venv)`) ✓

### Dependencies Installation *(5-10 minutes)*
- [ ] Upgrade pip:
  ```
  python -m pip install --upgrade pip
  ```
- [ ] Install all dependencies:
  ```
  pip install -r requirements.txt
  ```
  Shows: "Successfully installed X packages" ✓
- [ ] List installed packages to verify:
  ```
  pip list
  ```
  Should show 50+ packages ✓

### Database Initialization *(One-time)*
- [ ] Start SQL Server LocalDB:
  ```
  sqllocaldb start MSSQLLocalDB
  ```
- [ ] Initialize database:
  ```
  python -c "from db.session import init_db; init_db(); print('✓ Database ready!')"
  ```
  Shows: "✓ Database ready!" ✓

---

## **PHASE 3: RUN APPLICATION** *(Daily Use)*

### Startup
- [ ] Virtual environment still activated (check for `(.venv)` in prompt)
- [ ] If not activated:
  ```
  .venv\Scripts\activate
  ```
- [ ] Start SQL Server LocalDB:
  ```
  sqllocaldb start MSSQLLocalDB
  ```
- [ ] Run Flask application:
  ```
  python app.py
  ```
  Shows:
  ```
  * Running on http://127.0.0.1:5000
  ```
  ✓

### Access Web UI
- [ ] Open web browser (Chrome, Firefox, Edge)
- [ ] Go to: **http://localhost:5000**
- [ ] See dashboard with 8 workflow buttons ✓

---

## **PHASE 4: TEST WORKFLOW** *(Verify Everything Works)*

### Run Full Workflow via UI
- [ ] Click **Initialize** button
  - Should see message: "Database initialized"
- [ ] Click **Ingest** button
  - Should see message: "Ingested 8 records"
- [ ] Click **Classify** button
  - Should see message with classification results
- [ ] Click **Risk Assessment** button
  - Should show risk scores
- [ ] Click **Solution Detection** button
  - Should detect solutions
- [ ] Click **ML Prediction** button
  - Should show predictions
- [ ] Click **Consolidation** button
  - Should consolidate data
- [ ] Click **Blockers** button
  - Should detect blockers and populate supporting tables

### Verify Data Tables
- [ ] Click **Data Tables** in navigation
- [ ] Verify all tabs load:
  - [ ] **Vulnerabilities** - Shows 8 records
  - [ ] **Remediation Logs** - Shows 35+ records
  - [ ] **Unresolved Cases** - Shows 3-4 records
  - [ ] **Historical Fixes** - Shows 30 records
  - [ ] **Blockers** - Shows 4 records
  - [ ] **ML Models** - Shows 3 models

---

## **PHASE 5: VERIFY DATABASE** *(Optional)*

### Check Database Content
- [ ] Open Command Prompt (Admin)
- [ ] Connect to LocalDB:
  ```
  sqlcmd -S "(LocalDB)\MSSQLLocalDB"
  ```
- [ ] Run these commands:
  ```
  USE VO;
  SELECT COUNT(*) FROM dbo.vulnerability_records;
  SELECT COUNT(*) FROM dbo.ml_model_versions;
  SELECT COUNT(*) FROM dbo.historical_fixes;
  SELECT COUNT(*) FROM dbo.remediation_logs;
  SELECT COUNT(*) FROM dbo.unresolved_cases;
  GO
  exit
  ```
- [ ] Should show record counts:
  - vulnerability_records: 8 ✓
  - ml_model_versions: 3 ✓
  - historical_fixes: 30 ✓
  - remediation_logs: 35+ ✓
  - unresolved_cases: 3-4 ✓

---

## **PHASE 6: DAILY STARTUP** *(After Setup Complete)*

Every time you want to use the application:

1. [ ] Open Command Prompt (or PowerShell)
2. [ ] Navigate to project folder:
   ```
   cd C:\Users\YourUsername\Desktop\VulnerabilityOperation
   ```
3. [ ] Activate virtual environment:
   ```
   .venv\Scripts\activate
   ```
4. [ ] Start SQL Server LocalDB:
   ```
   sqllocaldb start MSSQLLocalDB
   ```
5. [ ] Run Flask:
   ```
   python app.py
   ```
6. [ ] Open browser to: **http://localhost:5000**

---

## **TROUBLESHOOTING CHECKLIST**

### Issue: "Module not found" error when running app
- [ ] Virtual environment activated? (Check for `(.venv)` in prompt)
- [ ] Install missing module: `pip install flask flask-cors`
- [ ] Reinstall all dependencies: `pip install -r requirements.txt`

### Issue: "Cannot connect to database"
- [ ] SQL Server LocalDB running?
  ```
  sqllocaldb start MSSQLLocalDB
  ```
- [ ] Database initialized?
  ```
  python -c "from db.session import init_db; init_db()"
  ```

### Issue: "Port 5000 already in use"
- [ ] Another Flask instance running?
- [ ] Kill process:
  ```
  netstat -ano | findstr :5000
  taskkill /PID <PID> /F
  ```
- [ ] Or run on different port:
  ```
  python -c "from app import app; app.run(port=5001)"
  ```
  Then use: `http://localhost:5001`

### Issue: "sample_vulnerabilities.json not found"
- [ ] Check `sample_data/` folder exists
- [ ] Verify files present:
  - `sample_vulnerabilities.json`
  - `training_solution_data.csv`
  - `training_risk_data.csv`
  - `training_blocker_data.csv`

---

## **NOTES & TIPS**

- **Virtual environment**: Always activate before running Flask
- **LocalDB**: Only needs to start once per computer restart
- **Port 5000**: Default web server port (can be changed if needed)
- **Data persistence**: All data saved in SQL Server database
- **Auto-refresh**: Dashboard updates every 5 seconds automatically

---

## **REFERENCE COMMANDS**

### Quick Reference Card

| Task | Command |
|------|---------|
| Activate environment | `.venv\Scripts\activate` |
| Deactivate environment | `deactivate` |
| Start LocalDB | `sqllocaldb start MSSQLLocalDB` |
| Start Flask app | `python app.py` |
| Run CLI workflow | `python scripts/run_full_flow_test.py` |
| Check setup | `python scripts/check_setup.py` |
| List dependencies | `pip list` |
| Update dependencies | `pip install --upgrade -r requirements.txt` |

---

## **COMPLETION STATUS**

- [ ] All Phase 1 checkboxes complete ✓
- [ ] All Phase 2 checkboxes complete ✓
- [ ] All Phase 3 checkboxes complete ✓
- [ ] All Phase 4 checkboxes complete ✓
- [ ] Application running successfully ✓

**SETUP COMPLETE! 🎉**

You can now use the Vulnerability Remediation Platform.

For detailed information: See `COMPLETE_SETUP_GUIDE.md`

