"""
Script to check if Python environment is set up correctly
"""
import sys
import subprocess
import os
from pathlib import Path


def check_python():
    """Check Python installation"""
    print("=" * 60)
    print("Python Environment Check")
    print("=" * 60)
    
    # Check Python version
    print("\n[1] Checking Python installation...")
    python_version = sys.version_info
    print(f"✓ Python {python_version.major}.{python_version.minor}.{python_version.micro} found")
    print(f"  Location: {sys.executable}")
    
    if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 9):
        print("⚠ WARNING: Python 3.9+ is recommended")
    else:
        print("✓ Python version is compatible")
    
    # Check pip
    print("\n[2] Checking pip installation...")
    try:
        import pip
        pip_version = pip.__version__
        print(f"✓ pip {pip_version} found")
    except ImportError:
        print("✗ pip not found")
        return False
    
    # Check required packages
    print("\n[3] Checking required packages...")
    required_packages = [
        'sqlalchemy',
        'pandas',
        'numpy',
        'scikit-learn',
        'requests',
        'langgraph',
        'langchain',
        'pydantic',
        'pyodbc'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✓ {package} installed")
        except ImportError:
            print(f"✗ {package} NOT installed")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n⚠ Missing packages: {', '.join(missing_packages)}")
        print("  Install with: pip install -r requirements.txt")
        return False
    
    # Check project structure
    print("\n[4] Checking project structure...")
    required_dirs = [
        'agents',
        'ml',
        'db',
        'orchestrator',
        'scripts',
        'sample_data'
    ]
    
    project_root = Path(__file__).parent.parent
    missing_dirs = []
    for dir_name in required_dirs:
        dir_path = project_root / dir_name
        if dir_path.exists():
            print(f"✓ {dir_name}/ directory found")
        else:
            print(f"✗ {dir_name}/ directory NOT found")
            missing_dirs.append(dir_name)
    
    # Check environment file
    print("\n[5] Checking configuration...")
    env_file = project_root / '.env'
    env_example = project_root / '.env.example'
    
    if env_file.exists():
        print("✓ .env file found")
    elif env_example.exists():
        print("⚠ .env file not found (but .env.example exists)")
        print("  Copy .env.example to .env and configure it")
    else:
        print("⚠ No .env files found")
    
    # Check database connection (if configured)
    print("\n[6] Checking database configuration...")
    if env_file.exists():
        from dotenv import load_dotenv
        load_dotenv(env_file)
        
        db_server = os.getenv('DB_SERVER')
        db_name = os.getenv('DB_NAME')
        
        if db_server and db_name:
            print(f"✓ Database configured: {db_server}/{db_name}")
            print("  Note: Actual connection test not performed")
        else:
            print("⚠ Database not configured in .env")
    else:
        print("⚠ Cannot check database (no .env file)")
    
    # Summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    
    if not missing_packages and not missing_dirs:
        print("✓ All checks passed! You're ready to use the platform.")
        print("\nNext steps:")
        print("  1. Configure .env file with your settings")
        print("  2. Initialize database: python main.py --init-db")
        print("  3. Test with sample data: python scripts/test_with_sample_data.py")
        return True
    else:
        print("⚠ Some issues found. Please fix them before proceeding.")
        return False


if __name__ == "__main__":
    try:
        success = check_python()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ Error during check: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
