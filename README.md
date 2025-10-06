# LotoBet Systems Web Scraper

A comprehensive Python web scraper for the LotoBet Systems web application. This scraper automates login, navigation, and data extraction from reports with intelligent handling of date fields, view buttons, pagination, and CSV exports.

## 🚀 Features

### Core Functionality
- **Automated Login**: Secure authentication to LotoBet Systems
- **Report Discovery**: Automatic detection and listing of available reports
- **Data Extraction**: Complete extraction of table data and text content
- **Multiple Output Formats**: JSON and CSV file generation

### Enhanced Features
- **📅 Smart Date Handling**: 
  - Single date field → Set to current date
  - Date range fields → Set yesterday through today
- **🔘 View Button Automation**: Auto-detect and click "Ver" buttons to generate reports
- **📄 Pagination Support**: Extract data across multiple pages automatically
- **📊 CSV Export Detection**: Find and download CSV/Excel export files
- **🛡️ Robust Error Handling**: Comprehensive logging and graceful fallback

## 📋 Requirements

### System Requirements
- Python 3.8+
- Chrome browser (for ChromeDriver)
- macOS, Windows, or Linux

### Python Dependencies
```bash
pip install -r requirements.txt
```

Required packages:
- `selenium==4.21.0` - Web automation
- `webdriver-manager==4.0.1` - ChromeDriver management
- `requests==2.32.3` - HTTP requests for CSV downloads
- `beautifulsoup4==4.12.3` - HTML parsing
- `pandas==2.2.0` - Data manipulation and CSV
- `lxml==4.9.4` - XML/HTML parser
- `python-dotenv==1.0.1` - Environment variable management

## 🔧 Installation

1. **Clone or Download** this repository
2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Create Environment File**:
   ```bash
   cp config_template.env .env
   ```

4. **Edit Configuration** in `.env`:
   ```env
   # Your LotoBet login credentials
   LOTOBET_USERNAME=your_username_here
   LOTOBET_PASSWORD=your_password_here
   
   # Optional settings
   LOTOBET_HEADLESS=true
   LOTOBET_TIMEOUT=30
   ```

## 🎯 Quick Start

### Basic Usage
```python
from dotenv import load_dotenv
from lotobet_scraper import LotoBetScraper, ScraperConfig

# Load environment variables
load_dotenv()

# Create scraper with configuration
config = ScraperConfig.from_env()
scraper = LotoBetScraper(config)

# Run scraper
scraper.run_scraping()
```

### Command Line Usage
```bash
# Run with basic scraping
python lotobet_scraper.py

# Run with visible browser (for debugging)
LOTOBET_HEADLESS=false python lotobet_scraper.py
```

## 📊 Enhanced Processing Pipeline

The scraper follows this intelligent workflow for each report:

1. **🌐 Navigate** to report URL
2. **📅 Auto-detect** date fields and fill:
   - Single date → Today's date  
   - Date range → Yesterday through today
3. **🔘 Click** "Ver" button to generate report data
4. **📄 Extract** data with pagination support
5. **📥 Detect** and download CSV export buttons
6. **💾 Save** complete report data (JSON + CSV)

### Example Enhanced Output
```
✓ Found 6 date fields
✓ Setting date range: yesterday to today
✓ Date range set successfully
✓ Found view button: Ver
✓ Clicked view button successfully
✓ Extract data from page 1
✓ Collection complete: 1 CSV file generated
```

## 🗂️ Output File Structure

### Directory Structure
```
output/
├── Report_Sales_12345_Report_Sales.json      # JSON report data
├── Report_Sales_20251002_160845.csv          # Downloaded CSV file
├── Report_Inventory_23456_Report_Inventory.json
└── Report_Inventory_20251002_160846.csv
```

### JSON Output Format
```json
{
  "report_id": "Report_Sales_12345",
  "report_name": "Sales Report",
  "report_type": "Sales Report", 
  "generated_date": "2025-10-02T16:08:45",
  "file_url": "https://site.com/reports/sales",
  "csv_files": ["report_sales_20251002.csv"],
  "csv_urls": ["https://site.com/export/sales.csv"],
  "file_size": "245 KB",
  "content": {
    "total_pages": 3,
    "page_data": [page1_data, page2_data, page3_data],
    "pagination_urls": ["url1", "url2", "url3"],
    "text_content": "Complete report text...",
    "tables": [
      {
        "headers": ["Date", "Sales", "Revenue"],
        "rows": [["2025-10-01", "100", "$1000"]],
        "row_count": 1
      }
    ]
  }
}
```

## 🛠️ Configuration Options

### Environment Variables (`.env`)
```env
# Required
LOTOBET_USERNAME=your_username
LOTOBET_PASSWORD=your_password

# Optional  
LOTOBET_HEADLESS=true          # Run browser invisibly
LOTOBET_TIMEOUT=30             # Page load timeout (seconds)
```

### Programmatic Configuration
```python
config = ScraperConfig(
    base_url="https://bamerican.lotobet.net",
    login_url="https://bamerican.lotobet.net/Acceso.aspx", 
    reports_url="https://bamerican.lotobet.net/MisReportes.aspx",
    username="your_username",
    password="your_password",
    headless=False,             # Show browser window
    wait_timeout=30,            # Wait timeout for elements
    retry_attempts=3            # Retry failed operations
)
```

## 🔍 Advanced Usage Examples

### Single Report Processing
```python
scraper = LotoBetScraper(config)
scraper.setup_driver()

if scraper.login():
    scraper.navigate_to_reports()
    reports = scraper.get_report_list()
    
    # Process first report with enhancements
    first_report = reports[0]
    report_data = scraper.scrape_report_with_enhancements(first_report)
    
    if report_data:
        scraper.save_report_data(report_data)
        print(f"CSV files: {report_data.csv_files}")
```

### Custom Date Handling
```python
# The scraper automatically handles dates, but you can customize:

# Single date field → Uses today's date
date_field.send_keys("2025-10-02")

# Date range fields → Uses yesterday to today  
range_start.send_keys("2025-10-01")
range_end.send_keys("2025-10-02")
```

### Export Detection
```python
# Automatic CSV download detection
export_url = scraper.search_for_export_button()
if export_url:
    csv_file = scraper.download_csv_from_url(export_url, "my_report")
    print(f"Downloaded: {csv_file}")
```

## 🚨 Troubleshooting

### Common Issues

#### ChromeDriver Exec Format Error (macOS ARM64)
```bash
# Fix: Install ChromeDriver via Homebrew
brew install chromedriver

# Or run the fix script
python fix_chromedriver.py
```

#### Login Failures
- ✅ **Check credentials** in `.env` file
- ✅ **Verify website URL** hasn't changed
- ✅ **Enable visible browser** for debugging:
  ```bash
  LOTOBET_HEADLESS=false python lotobet_scraper.py
  ```

#### Date Fields Not Detected
- ✅ **Check page source** for date input patterns
- ✅ **Enable debug logging** to see element detection
- ✅ **Verify date formats** (YYYY-MM-DD, MM/DD/YYYY)

#### View Button Not Found
- ✅ **Manually inspect** page for exact button text
- ✅ **Check JavaScript** - generated buttons
- ✅ **Use visible browser** mode for inspection

#### CSV Export Issues
- ✅ **Confirm export URL** accessibility
- ✅ **Check browser permissions** for downloads
- ✅ **Verify timing** after clicking export button

### Debug Mode
```bash
# Enable visible browser and detailed logging
LOTOBET_HEADLESS=false python lotobet_scraper.py
```

### Log Files
- **Primary Log**: `lotobet_scraper.log`
- **Console Output**: Real-time status updates
- **Download Logs**: Browser download events

## 📈 Performance & Optimization

### Speed Optimizations
- **Headless Mode**: Faster execution (default)
- **Parallel Processing**: Efficient report handling
- **Smart Waiting**: Adaptive delays based on page load
- **Selective Scraping**: Only extract relevant data

### Memory Management
- **Page Cleanup**: Automatic memory cleanup
- **Connection Pooling**: Reuse HTTP connections
- **Iterative Processing**: One report at a time

### Rate Limiting
- **2-second delays** between reports (respectful)
- **Automatic pagination** handling
- **Retry mechanisms** for failed operations

## 🔒 Security & Privacy

- **Credential Protection**: Store credentials in `.env` file
- **HTTPS Only**: All connections use secure HTTPS
- **No Data Storage**: Credentials not saved in script
- **Local Downloads**: Files saved locally only

## 📝 Logging & Monitoring

### Log Levels
- **INFO**: Normal operations and progress
- **WARNING**: Non-critical issues  
- **ERROR**: Failed operations requiring attention
- **DEBUG**: Detailed element detection (enabled in debug mode)

### Status Messages
```
✓ Login successful: Found success indicator: menu
✓ Navigation successful: Current URL: MisReportes.aspx  
✓ Found 21 report links: Added report: Sales Report
✓ Enhanced report processing completed
```

## 🎯 Use Cases

### Business Intelligence
- **Daily Report Extraction**: Automated data collection
- **Multi-Site Monitoring**: Handle multiple report pages  
- **Data Validation**: Comprehensive extraction and verification

### Data Analysis  
- **Historical Data**: Extract trends and patterns
- **Automated Pipelines**: Integrate with downstream systems
- **Excel/CSV Export**: Ready-to-use data formats

### Compliance & Documentation
- **Regular Auditing**: Scheduled report generation
- **Documentation**: Generate report summaries
- **Cross-Platform**: Works on macOS, Windows, Linux

## 🚀 Future Enhancements

Potential areas for development:
- **Scheduled Execution**: Cron-based automated runs
- **Advanced Date Ranges**: Custom date selection  
- **Multi-Format Support**: Excel, PDF export handling
- **API Integration**: Direct database connections
- **Cloud Deployment**: AWS/GCP automation support
- **Dashboard Integration**: Real-time monitoring interface

## 📞 Support

### Self-Service Debugging
1. **Enable Debug Mode**: `LOTOBET_HEADLESS=false python lotobet_scraper.py`
2. **Check Logs**: Examine `lotobet_scraper.log` file
3. **Verify Credentials**: Confirm `.env` file configuration
4. **Test Browser**: Ensure ChromeDriver compatibility

### Common Solutions
- **ChromeDriver Issues**: Run `python fix_chromedriver.py`
- **Login Problems**: Check credentials and URL changes  
- **Element Detection**: Use visible browser mode for inspection
- **Performance**: Enable headless mode, check system resources

---

## 📄 License

This project is provided as-is for educational and business automation purposes. Please ensure compliance with the target website's terms of service and respect their rate limits during use.

**Note**: This scraper automates interactions with a web application. Always ensure you have permission to scrape data and comply with relevant terms of service and data protection regulations.