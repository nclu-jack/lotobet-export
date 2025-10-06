#!/usr/bin/env python3
"""
ChromeDriver Fix for macOS ARM64 (Apple Silicon)

This script fixes ChromeDriver compatibility issues on Apple Silicon Macs.
"""

import os
import sys
import subprocess
import zipfile
import requests
from pathlib import Path
import shutil

def detect_system():
    """Detect system architecture."""
    import platform
    
    system_info = {
        'system': platform.system(),
        'machine': platform.machine(),
        'architecture': platform.architecture()[0],
        'processor': platform.processor()
    }
    
    print(f"System: {system_info['system']}")
    print(f"Machine: {system_info['machine']}")
    print(f"Architecture: {system_info['architecture']}")
    print(f"Processor: {system_info['processor']}")
    
    return system_info

def clear_chromedriver_cache():
    """Clear existing ChromeDriver cache."""
    cache_paths = [
        Path.home() / ".wdm",
        Path.home() / ".cache" / "selenium",
        "/tmp/chromedriver"
    ]
    
    print("\n🧹 Clearing ChromeDriver cache...")
    
    for cache_path in cache_paths:
        if cache_path.exists():
            try:
                shutil.rmtree(cache_path)
                print(f"✓ Cleared: {cache_path}")
            except Exception as e:
                print(f"⚠️ Could not clear {cache_path}: {e}")

def install_chrome_from_homebrew():
    """Install Chrome via Homebrew if not present."""
    print("\n🍺 Checking Chrome installation...")
    
    # Check if Chrome is installed in common locations
    chrome_paths = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/opt/homebrew/bin/google-chrome-stable",
        "/usr/local/bin/google-chrome-stable"
    ]
    
    chrome_found = False
    for path in chrome_paths:
        if os.path.exists(path):
            print(f"✓ Chrome found at: {path}")
            chrome_found = True
            break
    
    if not chrome_found:
        print("⚠️ Chrome not found in standard locations")
        print("Installing Chrome via Homebrew...")
        
        try:
            # Install Chrome via Homebrew
            subprocess.check_call([
                "brew", "install", "--cask", "google-chrome"
            ])
            print("✓ Chrome installed successfully")
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("❌ Failed to install Chrome via Homebrew")
            print("📋 Please install Chrome manually from: https://www.google.com/chrome/")
    
    return chrome_found

def download_chromedriver_manually():
    """Download ChromeDriver manually with correct architecture."""
    system_info = detect_system()
    
    # Determine correct ChromeDriver version
    chrome_version = get_chrome_version()
    chromedriver_version = get_chromedriver_version_for_chrome(chrome_version)
    
    print(f"\n📦 Downloading ChromeDriver {chromedriver_version}...")
    
    # Download URL for Apple Silicon Macs
    if system_info['machine'] == 'arm64':
        download_url = f"https://googlechromelabs.github.io/chrome-for-testing/known-good-versions-with-downloads.json"
    else:
        download_url = f"https://chromedriver.storage.googleapis.com/{chromedriver_version}/chromedriver_mac64.zip"
    
    try:
        # Create downloads directory
        download_dir = Path.home() / "Downloads" / "chromedriver_fix"
        download_dir.mkdir(parents=True, exist_ok=True)
        
        # Download ChromeDriver
        zip_path = download_dir / "chromedriver.zip"
        
        # For Apple Silicon, we need to get the correct download URL
        if system_info['machine'] == 'arm64':
            response = requests.get(download_url)
            data = response.json()
            
            # Find version for Apple Silicon
            for version in reversed(data['versions']):
                downloads = version.get('downloads', {})
                mac_arm_chromedriver = downloads.get('chromedriver', [])
                for download in mac_arm_chromedriver:
                    if download['platform'] == 'mac-arm64':  # Apple Silicon
                        download_url = download['url']
                        break
                if download_url != f"https://googlechromelabs.github.io/chrome-for-testing/known-good-versions-with-downloads.json":
                    break
        
        # Download the file
        print(f"Downloading from: {download_url}")
        response = requests.get(download_url)
        response.raise_for_status()
        
        with open(zip_path, 'wb') as f:
            f.write(response.content)
        
        # Extract ChromeDriver
        extract_dir = download_dir
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_dir)
        
        # Find chromedriver executable
        chromedriver_path = None
        for root, dirs, files in os.walk(extract_dir):
            for file in files:
                if file == 'chromedriver':
                    chromedriver_path = os.path.join(root, file)
                    break
            if chromedriver_path:
                break
        
        if chromedriver_path:
            # Make executable
            os.chmod(chromedriver_path, 0o755)
            
            # Move to system location
            system_location = "/usr/local/bin/chromedriver"
            try:
                shutil.move(chromedriver_path, system_location)
                os.chmod(system_location, 0o755)
                print(f"✓ ChromeDriver installed to: {system_location}")
                return system_location
            except PermissionError:
                print(f"⚠️ Permission denied moving to {system_location}")
                print(f"✓ ChromeDriver available at: {chromedriver_path}")
                return chromedriver_path
        else:
            print("❌ ChromeDriver executable not found in downloaded archive")
            return None
            
    except Exception as e:
        print(f"❌ Failed to download ChromeDriver: {e}")
        return None

def get_chrome_version():
    """Get installed Chrome version."""
    chrome_executables = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/opt/homebrew/bin/google-chrome-stable",
        "/usr/local/bin/google-chrome-stable"
    ]
    
    for chrome_path in chrome_executables:
        if os.path.exists(chrome_path):
            try:
                result = subprocess.run([chrome_path, "--version"], 
                                     capture_output=True, text=True, timeout=10)
                version = result.stdout.strip().replace("Google Chrome ", "")
                print(f"Chrome version: {version}")
                return version
            except Exception as e:
                continue
    
    print("⚠️ Could not determine Chrome version")
    return "120.0.6099.199"  # Default fallback

def get_chromedriver_version_for_chrome(chrome_version):
    """Get compatible ChromeDriver version for Chrome version."""
    # Chrome version format: "120.0.6099.199"
    # ChromeDriver version format: "120.0.6099.109"
    
    major_version = chrome_version.split('.')[0]
    
    try:
        # Get latest ChromeDriver version for this major Chrome version
        response = requests.get(f"https://chromedriver.storage.googleapis.com/LATEST_RELEASE_{major_version}")
        if response.status_code == 200:
            chromedriver_version = response.text.strip()
            print(f"Compatible ChromeDriver version: {chromedriver_version}")
            return chromedriver_version
    except Exception:
        pass
    
    # Fallback to a known compatible version
    fallback_version = f"{major_version}.0.6099.109"
    print(f"Using fallback ChromeDriver version: {fallback_version}")
    return fallback_version

def test_chromedriver():
    """Test ChromeDriver installation."""
    print("\n🧪 Testing ChromeDriver installation...")
    
    try:
        test_script = """
import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service

# Try different ways to initialize ChromeDriver
attempts = [
    lambda: webdriver.Chrome(),  # Auto-detect
    lambda: webdriver.Chrome(service=Service("/usr/local/bin/chromedriver")),
    lambda: webdriver.Chrome(service=Service("./chromedriver"))
]

for i, attempt in enumerate(attempts, 1):
    try:
        driver = attempt()
        driver.get("https://www.google.com")
        print(f"✓ Attempt {i}: Success!")
        driver.quit()
        break
    except Exception as e:
        print(f"✗ Attempt {i}: {e}")
        continue
else:
    print("❌ All ChromeDriver attempts failed")
"""
        
        # Create temporary test file
        with open("/tmp/test_chromedriver.py", "w") as f:
            f.write(test_script)
        
        # Run test
        result = subprocess.run([sys.executable, "/tmp/test_chromedriver.py"], 
                              capture_output=True, text=True)
        
        print(result.stdout)
        if result.stderr:
            print("Errors:", result.stderr)
        
        # Cleanup
        os.remove("/tmp/test_chromedriver.py")
        
        return "Success!" in result.stdout
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

def update_scraper_code():
    """Update scraper code with better ChromeDriver handling."""
    print("\n🔧 Updating scraper code...")
    
    # Updated ChromeDriver setup code
    updated_code = '''
        try:
            # Try multiple ChromeDriver initialization methods
            driver_options = [
                # Method 1: Auto-detection
                lambda: webdriver.Chrome(options=chrome_options),
                
                # Method 2: Specified path
                lambda: webdriver.Chrome(service=Service("/usr/local/bin/chromedriver"), options=chrome_options),
                
                # Method 3: Homebrew path (Apple Silicon)
                lambda: webdriver.Chrome(service=Service("/opt/homebrew/bin/chromedriver"), options=chrome_options),
                
                # Method 4: WebDriver Manager
                lambda: webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
            ]
            
            for i, driver_init in enumerate(driver_options, 1):
                try:
                    self.driver = driver_init()
                    logger.info(f"WebDriver initialized successfully with method {i}")
                    break
                except Exception as e:
                    logger.warning(f"Method {i} failed: {e}")
                    continue
            else:
                raise Exception("All ChromeDriver initialization methods failed")
                
        except Exception as e:
            logger.error(f"Failed to initialize WebDriver: {e}")
            raise
'''
    
    print("✓ Suggested code update provided")
    return updated_code

def main():
    """Main fix function."""
    print("🔧 ChromePlayer Fix for Apple Silicon Macs")
    print("=" * 50)
    
    # Detect system
    system_info = detect_system()
    
    # Clear cache first
    clear_chromedriver_cache()
    
    # Install Chrome if needed
    install_chrome_from_homebrew()
    
    # Download ChromeDriver manually
    chromedriver_path = download_chromedriver_manually()
    
    if chromedriver_path:
        # Test installation
        test_success = test_chromedriver()
        
        if test_success:
            print("\n✅ ChromeDriver fix completed successfully!")
            print("🚀 You can now run your scraper:")
            print("   python lotobet_scraper.py")
        else:
            print("\n⚠️ ChromeDriver installed but test failed")
            print("Try running the scraper again")
    else:
        print("\n❌ ChromeDriver installation failed")
        print("📋 Manual steps:")
        print("1. Visit: https://googlechromelabs.github.io/chrome-for-testing/")
        print("2. Download ChromeDriver for macOS ARM64")
        print("3. Extract and move to /usr/local/bin/")
        print("4. Make executable: chmod +x /usr/local/bin/chromedriver")

if __name__ == "__main__":
    main()
