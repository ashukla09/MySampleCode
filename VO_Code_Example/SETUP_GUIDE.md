# Setup Guide - Python Installation & Configuration

## Issue: "Python was not found"

This error occurs when Python is not installed or not in your system PATH.

## Solution Steps

### Option 1: Install Python from python.org (Recommended)

1. **Download Python:**
   - Go to https://www.python.org/downloads/
   - Download Python 3.9 or newer (3.11 recommended)
   - Choose Windows installer (64-bit)

2. **Install Python:**
   - Run the installer
   - **IMPORTANT:** Check "Add Python to PATH" checkbox
   - Click "Install Now"
   - Wait for installation to complete

3. **Verify Installation:**
   ```bash
   python --version
   ```
   Should show: `Python 3.x.x`

4. **Verify pip:**
   ```bash
   pip --version
   ```
   Should show: `pip x.x.x`

### Option 2: Install via Microsoft Store (Alternative)

1. Open Microsoft Store
2. Search for "Python 3.11" or "Python 3.12"
3. Click "Get" or "Install"
4. Wait for installation

**Note:** After Microsoft Store installation, you may need to disable the Windows app execution alias:
- Go to Settings > Apps > Advanced app settings > App execution aliases
- Turn OFF "python.exe" and "python3.exe" aliases
- This prevents Windows from opening Microsoft Store when you type `python`

### Option 3: Use Anaconda/Miniconda (For Data Science)

1. Download Anaconda: https://www.anaconda.com/download
2. Install Anaconda (includes Python)
3. Use Anaconda Prompt or add to PATH

## Verify Python Installation

After installation, open a **new** Command Prompt or PowerShell window and run:

```bash
python --version
pip --version
```

If both commands work, Python is installed correctly.

## Install Project Dependencies

Once Python is working:

```bash
# Navigate to project directory
cd C:\Users\Admin\OneDrive\Desktop\VulnerabilityOperation

# Install dependencies
pip install -r requirements.txt
```

## Troubleshooting

### Python command not recognized

1. **Check if Python is installed:**
   ```bash
   where python
   ```
   If nothing shows, Python is not in PATH.

2. **Add Python to PATH manually:**
   - Find Python installation (usually `C:\Users\<YourUser>\AppData\Local\Programs\Python\Python3xx\`)
   - Or `C:\Python3xx\`
   - Add to System Environment Variables:
     - Right-click "This PC" > Properties
     - Advanced system settings > Environment Variables
     - Under "System variables", find "Path"
     - Click "Edit" > "New"
     - Add: `C:\Users\<YourUser>\AppData\Local\Programs\Python\Python3xx\`
     - Add: `C:\Users\<YourUser>\AppData\Local\Programs\Python\Python3xx\Scripts\`
     - Click OK on all dialogs
   - **Restart Command Prompt/PowerShell**

3. **Alternative: Use full path:**
   ```bash
   C:\Users\<YourUser>\AppData\Local\Programs\Python\Python3xx\python.exe --version
   ```

### pip command not recognized

1. **Try python -m pip instead:**
   ```bash
   python -m pip --version
   python -m pip install -r requirements.txt
   ```

2. **Reinstall Python with "Add to PATH" option**

### Multiple Python installations

If you have multiple Python versions:

```bash
# Check all Python installations
where python
where python3

# Use specific version
py -3.11 --version
py -3.12 --version

# Install with specific version
py -3.11 -m pip install -r requirements.txt
```

## Quick Test

After setup, test the installation:

```bash
# Test Python
python --version

# Test pip
pip --version

# Install a test package
pip install requests

# Test import
python -c "import requests; print('Success!')"
```

## Next Steps

Once Python is working:

1. **Install project dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up environment variables:**
   ```bash
   copy .env.example .env
   # Edit .env with your configuration
   ```

3. **Initialize database:**
   ```bash
   python main.py --init-db
   ```

4. **Test with sample data:**
   ```bash
   python scripts/test_with_sample_data.py
   ```

## Need Help?

If you're still having issues:

1. Check Python installation: `python --version`
2. Check pip: `pip --version`
3. Check PATH: `echo %PATH%` (Windows CMD) or `$env:PATH` (PowerShell)
4. Try using `py` launcher: `py --version`
