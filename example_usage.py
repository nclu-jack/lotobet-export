#!/usr/bin/env python3
"""
Example usage of the LotoBet Scraper

This script demonstrates how to use the unified LotoBet scraper
with all enhanced features integrated (date handling, pagination, CSV export).
"""

import os
from dotenv import load_dotenv
from lotobet_scraper import LotoBetScraper, ScraperConfig

def example_basic_usage():
    """Basic usage example with environment variables."""
    print("=== Basic Usage Example ===")
    
    # Load environment variables from .env file
    load_dotenv()
    
    # Create configuration from environment
    config = ScraperConfig.from_env()
    
    # Validate credentials
    if not config.username or not config.password:
        print("Error: Please set LOTOBET_USERNAME and LOTOBET_PASSWORD in .env file")
        return
    
    # Create and run scraper
    scraper = LotoBetScraper(config)
    scraper.run()

def example_custom_config():
    """Example with custom configuration."""
    print("=== Custom Configuration Example ===")
    
    # Create custom configuration
    config = ScraperConfig(
        username="your_username",
        password="your_password",
        headless=True,  # Run in background
        wait_timeout=45,  # Longer timeout
        retry_attempts=5,  # More retry attempts
        retry_delay=3.0   # Longer delay between retries
    )
    
    # Create and run scraper
    scraper = LotoBetScraper(config)
    scraper.run()

def example_step_by_step():
    """Step-by-step execution example."""
    print("=== Step-by-Step Example ===")
    
    load_dotenv()
    config = ScraperConfig.from_env()
    
    if not config.username or not config.password:
        print("Error: Please set credentials in .env file")
        return
    
    scraper = LotoBetScraper(config)
    
    try:
        # Initialize WebDriver
        print("Setting up WebDriver...")
        scraper.setup_driver()
        
        # Login
        print("Attempting login...")
        if scraper.login():
            print("Login successful!")
            
            # Navigate to reports
            print("Navigating to reports...")
            if scraper.navigate_to_reports():
                print("Navigation successful!")
                
                # Get report list
                print("Getting report list...")
                reports = scraper.get_report_list()
                print(f"Found {len(reports)} reports")
                
                # Process first report only (for demo)
                if reports:
                    print(f"Processing first report: {reports[0].get('name', 'Unknown')}")
                    report_data = scraper.scrape_report_with_enhancements(reports[0])
                    if report_data:
                        scraper.save_report_data(report_data, "demo_output")
                        print("Report saved successfully!")
                    else:
                        print("Failed to extract report data")
                else:
                    print("No reports found")
            else:
                print("Navigation failed")
        else:
            print("Login failed")
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        scraper.cleanup()

def check_system_requirements():
    """Check if system meets requirements."""
    print("=== System Requirements Check ===")
    
    # Check Python version
    import sys
    print(f"Python version: {sys.version}")
    
    if sys.version_info < (3, 8):
        print("Warning: Python 3.8 or higher recommended")
    
    # Check required packages
    required_packages = [
        'selenium', 'webdriver_manager', 'requests', 
        'beautifulsoup4', 'pandas', 'python-dotenv'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package)
            print(f"✓ {package}")
        except ImportError:
            print(f"✗ {package} - Missing")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\nMissing packages. Install with:")
        print(f"pip install {' '.join(missing_packages)}")
    
    # Check Chrome installation
    try:
        from webdriver_manager.chrome import ChromeDriverManager
        driver_path = ChromeDriverManager().install()
        print(f"✓ Chrome driver available: {driver_path}")
    except Exception as e:
        print(f"✗ Chrome driver: {e}")
    
    # Check environment
    env_file = os.path.exists('.env')
    print(f"{'✓' if env_file else '✗'} .env configuration file")
    
    if not env_file:
        print("Create .env file with your credentials (see config_template.env)")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
        
        if mode == "basic":
            example_basic_usage()
        elif mode == "custom":
            example_custom_config()
        elif mode == "step":
            example_step_by_step()
        elif mode == "check":
            check_system_requirements()
        else:
            print(f"Unknown mode: {mode}")
            print("Available modes: basic, custom, step, check")
    else:
        print("LotoBet Scraper - Example Usage")
        print("=================================")
        print()
        print("Available examples:")
        print("  python example_usage.py basic   - Basic usage with .env file")
        print("  Python example_usage.py custom  - Custom configuration")
        print("  python example_usage.py step    - Step-by-step execution")
        print("  python example_usage.py check    - System requirements check")
        print()
        print("Or run:")
        print("  python lotobet_scraper.py       - Direct execution with .env")
        print()
        check_system_requirements()
