# MSME Schemes Extractor

A Selenium-based web scraper to extract information about schemes for Micro, Small and Medium Enterprises from India SME Forum website.

## Installation

1. Install the required packages:
```bash
pip install -r requirements.txt
```

## Usage

Run the script:
```bash
python main.py
```

The script will:
1. Navigate to the schemes page
2. Wait for the DataTable to load
3. Set the table to display 100 entries per page
4. Extract all rows containing enterprise-related schemes from the current page
5. Click "Next" button to navigate through all pages (3 pages for 284 entries)
6. Visit each scheme's detail page to extract complete information
7. Save the data to `msme_schemes.json`

## Output Format

The output JSON file contains:
- `extraction_date`: Timestamp of when the data was extracted
- `total_schemes`: Total number of schemes extracted
- `schemes`: Array of scheme objects, each containing:
  - `sr_no`: Serial number from the table
  - `state`: State name
  - `scheme_name`: Name of the scheme
  - `target_group`: Target group (enterprises type)
  - `sector`: Sector of the scheme
  - `detail_url`: URL to the detailed page
  - `details`: Object containing detailed information from the scheme page

## Configuration

To run in headless mode (without opening browser window), uncomment this line in the code:
```python
# options.add_argument('--headless')
```

## Notes

- The script includes delays between requests to be respectful to the server
- Only schemes with "Enterprise" or "Enterprises" in the target group are extracted
- The script handles dynamic content loading using explicit waits

