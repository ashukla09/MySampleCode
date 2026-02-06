#!/bin/bash
# Shell script to install Python dependencies on Linux/Mac

echo "========================================"
echo "Installing Dependencies"
echo "========================================"
echo

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.9 or newer"
    exit 1
fi

echo "Python found:"
python3 --version
echo

# Check if pip is available
if ! command -v pip3 &> /dev/null; then
    echo "ERROR: pip3 is not available"
    echo "Trying python3 -m pip..."
    if ! python3 -m pip --version &> /dev/null; then
        echo "ERROR: pip is not available"
        exit 1
    fi
    PIP_CMD="python3 -m pip"
else
    PIP_CMD="pip3"
fi

echo "pip found:"
$PIP_CMD --version
echo

# Upgrade pip first
echo "Upgrading pip..."
$PIP_CMD install --upgrade pip
echo

# Install requirements
echo "Installing project dependencies..."
$PIP_CMD install -r requirements.txt

if [ $? -ne 0 ]; then
    echo
    echo "ERROR: Failed to install dependencies"
    echo "Please check the error messages above"
    exit 1
fi

echo
echo "========================================"
echo "Installation Complete!"
echo "========================================"
echo
echo "Next steps:"
echo "  1. Copy .env.example to .env and configure it"
echo "  2. Run: python3 main.py --init-db"
echo "  3. Test: python3 scripts/test_with_sample_data.py"
echo
