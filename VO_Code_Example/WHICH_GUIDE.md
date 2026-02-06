# Setup Guides - Which One To Use?

Choose the right guide based on your needs:

---

## **📋 QUICK_SETUP.md** *(5-minute quick reference)*

**Use this if:**
- ✓ You're experienced with Python/development
- ✓ You want the fastest setup possible
- ✓ You prefer copy-paste commands
- ✓ You've done similar setups before

**What you get:**
- Pre-formatted commands
- Step-by-step in 6 main sections
- Quick troubleshooting tips
- Daily startup commands

**Time: 10-15 minutes** ⏱️

---

## **📖 COMPLETE_SETUP_GUIDE.md** *(Comprehensive guide)*

**Use this if:**
- ✓ You're new to Python/development
- ✓ You want detailed explanations
- ✓ You're setting up on a completely new computer
- ✓ You need to understand what each step does
- ✓ You prefer thorough troubleshooting

**What you get:**
- Detailed explanations for each step
- 12 complete phases
- Full troubleshooting section
- Project structure overview
- System requirements table
- Getting help section

**Time: 15-30 minutes** ⏱️

---

## **✅ SETUP_CHECKLIST.md** *(Printable checklist)*

**Use this if:**
- ✓ You like checking off completed items
- ✓ You need a physical reference
- ✓ You want to track progress visually
- ✓ You're setting up multiple systems

**What you get:**
- 6 phases with checkboxes
- Printable format
- Quick verification steps
- Daily startup checklist
- Troubleshooting checklist
- Quick reference table

**Time: 10-15 minutes** ⏱️

---

## **🚀 RECOMMENDED SETUP PATH**

### **For Windows Beginners:**
1. Read: **COMPLETE_SETUP_GUIDE.md** (Parts 1-5)
2. Follow: **SETUP_CHECKLIST.md** (Phases 1-4)
3. Bookmark: **QUICK_SETUP.md** (for future startups)

### **For Experienced Developers:**
1. Quick skim: **QUICK_SETUP.md** 
2. Run commands in order
3. Done!

### **For System Administrators (Multiple Systems):**
1. Review: **COMPLETE_SETUP_GUIDE.md** (System Requirements)
2. Print: **SETUP_CHECKLIST.md** (or create script from commands)
3. Execute on each system

---

## **📝 OTHER DOCUMENTATION**

| Document | Purpose |
|----------|---------|
| **README.md** | Project overview & features |
| **RUN_GUIDE.md** | How to use the application |
| **requirements.txt** | All Python packages needed |
| **SETUP_GUIDE.md** | Original setup notes |

---

## **⚡ QUICK START (Copy-Paste)**

If you just want to get going right now:

```
REM Navigate to project folder
cd C:\Users\YourName\Desktop\VulnerabilityOperation

REM Create virtual environment
python -m venv .venv

REM Activate it
.venv\Scripts\activate

REM Install dependencies (5-10 minutes)
pip install --upgrade pip
pip install -r requirements.txt

REM Initialize database
python -c "from db.session import init_db; init_db(); print('Ready!')"

REM Start the app
python app.py

REM Then open: http://localhost:5000
```

---

## **📞 NEED HELP?**

### **Command Not Recognized**
→ See: **COMPLETE_SETUP_GUIDE.md → Part 9: Troubleshooting**

### **Database Connection Failed**
→ See: **COMPLETE_SETUP_GUIDE.md → Part 4: Database Setup**

### **Port 5000 In Use**
→ See: **QUICK_SETUP.md → Section: If Something Goes Wrong**

### **General Confusion**
→ Follow: **SETUP_CHECKLIST.md** with printed checkboxes

---

## **✨ KEY POINTS TO REMEMBER**

1. **Python**: 3.12 or higher required
2. **Virtual Environment**: Always activate before running
3. **SQL Server LocalDB**: Free edition of SQL Server
4. **Port 5000**: Default web server port
5. **Daily Startup**: Activate environment + start LocalDB + run Flask

---

## **📊 SETUP TIMES**

- **First Time Setup**: 15-30 minutes (includes software installation)
- **Subsequent Startups**: 2-3 minutes (daily use)
- **Project Setup Only**: 10-15 minutes (prerequisites already installed)

The actual setup of the project code takes ~10 minutes once Python and SQL Server are installed.

---

**Choose your guide above and get started!** 🚀

Questions? Check the troubleshooting section in the guide you're following.

