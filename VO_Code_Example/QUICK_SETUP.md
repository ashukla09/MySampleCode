# Quick Setup - 5 Minute Express Installation

## **Prerequisites (One-time)**
- [ ] Python 3.12+ installed (https://www.python.org/downloads/)
- [ ] SQL Server LocalDB installed (https://www.microsoft.com/en-us/sql-server/sql-server-express)
- [ ] LocalDB started: `sqllocaldb start MSSQLLocalDB`

---

## **QUICK SETUP (Copy-Paste Ready)**

### **1. Navigate to Project**
```
cd C:\Users\YourUsername\OneDrive\Desktop\VulnerabilityOperation
```

### **2. Create & Setup Virtual Environment**
```
python -m venv .venv
.venv\Scripts\activate
```

### **3. Install All Dependencies** *(5-10 minutes)*
```
pip install --upgrade pip
pip install -r requirements.txt
pip install flask flask-cors
```

### **4. Initialize Database** *(One-time)*
```
python -c "from db.session import init_db; init_db(); print('✓ Database ready!')"
```

### **5. Run Application**
```
python app.py
```

### **6. Open in Browser**
```
http://localhost:5000
```

---

## **Using the App**

1. Click **Initialize** (clears database)
2. Click **Ingest** (loads 8 vulnerabilities)
3. Click **Classify** (classifies data)
4. Click **Risk Assessment**
5. Click **Solution Detection**
6. Click **ML Prediction**
7. Click **Consolidation**
8. Click **Blockers** (populates all supporting tables)
9. View **Data Tables** tab to see all data

---

## **Run Command-Line Workflow** (Alternative)

Instead of clicking buttons:
```
.venv\Scripts\activate
python scripts/run_full_flow_test.py
```

---

## **Daily Startup** (After Setup)

```
.venv\Scripts\activate
sqllocaldb start MSSQLLocalDB
python app.py
```

Then open: `http://localhost:5000`

---

## **If Something Goes Wrong**

### Port 5000 In Use?
```
python -c "from app import app; app.run(port=5001)"
```
Then use: `http://localhost:5001`

### Database Not Found?
```
sqllocaldb start MSSQLLocalDB
python -c "from db.session import init_db; init_db()"
```

### Dependencies Missing?
```
pip install -r requirements.txt
pip install flask flask-cors
```

---

## **Verify Everything Works**

```
python scripts/check_setup.py
```

Should show all green checkmarks ✓

---

**Total Setup Time: 10-15 minutes** ⏱️

See `COMPLETE_SETUP_GUIDE.md` for detailed troubleshooting.

