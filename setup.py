#!/usr/bin/env python3
"""
LotoBet Scraper Setup Script

This script automates the setup process for the LotoBet web scraper.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    version = sys.version_info
    print(f"✓ Python version: {version.major}.{version.minor}.{version.micro}")
    
    if version < (3, 8):
        print("❌ Python 3.8 or higher is required")
        return False
    return True

def install_requirements():
    """Install required packages."""
    print("\n📦 Installing required packages...")
    
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ])
        print("✓ All packages installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install packages: {e}")
        return False

def setup_configuration():
    """Set up configuration files."""
    print("\n⚙️ Setting up configuration...")
    
    env_file = Path(".env")
    config_template = Path("config_template.env")
    
    if env_file.exists():
        print("✓ .env file already exists")
        return True
    
    if not config_template.exists():
        print("❌ Configuration template not found")
        return False
    
    # Copy template to .env
    try:
        shutil.copy(config_template, env_file)
        print("✓ Created .env file from template")
        print("📝 Please edit .env file with your credentials")
        return True
    except Exception as e:
        print(f"❌ Failed to create .env file: {e}")
        return False

def check_chrome_browser():
    """Check if Chrome browser is available."""
    print("\n🌐 Checking Chrome browser...")
    
    chrome_paths = [
        "/usr/bin/google-chrome",
        "/usr/bin/chromium-browser", 
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
        "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe"
    ]
    
    chrome_found = False
    for path in chrome_paths:
        if os.path.exists(path):
            print(f"✓ Chrome browser found at: {path}")
            chrome_found = True
            break
    
    if not chrome_found:
        print("⚠️ Chrome browser not found in standard locations")
        print("   Please ensure Google Chrome is installed")
    
    return chrome_found

def create_directories():
    """Create necessary directories."""
    print("\n📁 Creating output directories...")
    
    directories = ["output", "logs", "scraped_data"]
    
    for directory in directories:
        try:
            os.makedirs(directory, exist_ok=True)
            print(f"✓ Created directory: {directory}")
        except Exception as e:
            print(f"❌ Failed to create directory {directory}: {e}")

def run_html_analysis():
    """Run HTML analysis if HTML file exists."""
    print("\n🔍 Running HTML analysis...")
    
    html_file = Path("LotoBet Systems.html")
    if html_file.exists():
        try:
            subprocess.check_call([
                sys.executable, "html_analyzer.py"
            ])
            print("✓ HTML analysis completed")
            return True
        except subprocess.CalledProcessError:
            print("⚠️ HTML analysis failed (optional)")
            return False
    else:
        print("⚠️ HTML file not found (optional)")
        return False

def print_next_steps():
    """Print next steps for the user."""
    print("\n" + "="*60)
    print("🚀 SETUP COMPLETE!")
    print("="*60)
    print("\n📋 NEXT STEPS:")
    print("1. Edit .env file with your LotoBet credentials:")
    print("   LOTOBET_USERNAME=your_username")
    print("   LOTOBET_PASSWORD=your_password")
    print("\n2. Test the setup:")
    print("   python example_usage.py check")
    print("\n3. Run basic example:")
    print("   python example_usage.py basic")
    print("\n4. Start scraping:")
    print("   python lotobet_scraper.py")
    print("\n📚 Documentation:")
    print("   README.md - Complete documentation")
    print("   example_usage.py - Usage examples")
    print("   html_analysis_report.json - HTML structure analysis")
    print("\n🆘 Troubleshooting:")
    print("   Check lotobet_scraper.log for detailed logs")
    print("   Run with LOTOBET_HEADLESS=false for debugging")

def main():
    """Main setup function."""
    print("🔧 LotoBet Scraper Setup")
    print("="*40)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Install requirements
    if not install_requirements():
        print("\n❌ Setup failed during package installation")
        sys.exit(1)
    
    # Setup configuration
    if not setup_configuration():
        print("\n❌ Setup failed during configuration")
        sys.exit(1)
    
    # Check Chrome browser
    check_chrome_browser()
    
    # Create directories
    create_directories()
    
    # Run HTML analysis (optional)
    run_html_analysis()
    
    # Print next steps
    print_next_steps()

if __name__ == "__main__":
    main()
