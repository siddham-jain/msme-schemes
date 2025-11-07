"""
MSME Schemes Extractor
Extracts scheme information for Micro, Small and Medium Enterprises from India SME Forum
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import json
import time
from datetime import datetime


class MSMESchemeExtractor:
    def __init__(self, base_url="https://www.indiasmeforum.org"):
        self.base_url = base_url
        self.schemes_url = f"{base_url}/state_schemes.php"
        self.driver = None
        self.schemes_data = []
        
    def setup_driver(self):
        """Initialize Chrome driver with options"""
        options = webdriver.ChromeOptions()
        options.add_argument('--start-maximized')
        options.add_argument('--disable-blink-features=AutomationControlled')
        # Uncomment the line below to run in headless mode
        # options.add_argument('--headless')
        
        self.driver = webdriver.Chrome(options=options)
        self.driver.implicitly_wait(10)
        
    def wait_for_table_load(self):
        """Wait for the DataTable to fully load"""
        try:
            # Wait for the table to be present
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.ID, "example"))
            )
            # Wait for the tbody to have rows
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "#example tbody tr"))
            )
            # Additional wait for DataTable to finish processing
            time.sleep(2)
            return True
        except TimeoutException:
            print("Timeout waiting for table to load")
            return False
    
    def set_entries_per_page(self, entries=100):
        """Set the number of entries to display per page"""
        try:
            print(f"Setting entries per page to {entries}...")
            # Find the select dropdown
            select_element = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.NAME, "example_length"))
            )
            
            # Find the option with value matching entries
            option = select_element.find_element(By.XPATH, f".//option[@value='{entries}']")
            option.click()
            
            # Wait for the table to reload with new entries
            time.sleep(2)
            
            # Wait for the table to be ready again
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "#example tbody tr"))
            )
            
            print(f"✓ Successfully set to {entries} entries per page\n")
            return True
        except Exception as e:
            print(f"Error setting entries per page: {str(e)}")
            return False
    
    def is_enterprise_scheme(self, target_group, scheme_name=""):
        """Check if the scheme is for enterprises by checking both target group and scheme name"""
        # Check target group
        if target_group:
            target_group_lower = target_group.lower()
            if "enterprise" in target_group_lower:
                return True
        
        # Check scheme name if target group doesn't contain "enterprise"
        if scheme_name:
            scheme_name_lower = scheme_name.lower()
            # Check for various enterprise-related keywords
            enterprise_keywords = ["enterprise", "msme", "sme", "micro", "small", "medium"]
            if any(keyword in scheme_name_lower for keyword in enterprise_keywords):
                return True
        
        return False
    
    def extract_current_page_rows(self, page_num):
        """Extract rows from the current page"""
        rows_data = []
        
        try:
            # Find all rows in the table body on current page
            rows = self.driver.find_elements(By.CSS_SELECTOR, "#example tbody tr")
            print(f"Page {page_num}: Found {len(rows)} rows on this page")
            
            for idx, row in enumerate(rows, 1):
                try:
                    # Extract data from each column
                    columns = row.find_elements(By.TAG_NAME, "td")
                    
                    if len(columns) < 6:
                        continue
                    
                    sr_no = columns[0].text.strip()
                    state = columns[1].text.strip()
                    scheme_name = columns[2].text.strip()
                    target_group = columns[3].text.strip()
                    sector = columns[4].text.strip()
                    
                    # Check if this is an enterprise scheme (check both target_group and scheme_name)
                    if not self.is_enterprise_scheme(target_group, scheme_name):
                        print(f"  Row {idx}: Skipping - Target: '{target_group}', Scheme: '{scheme_name[:50] if scheme_name else 'N/A'}'")
                        continue
                    
                    # Extract the "View details" link
                    try:
                        link_element = columns[5].find_element(By.TAG_NAME, "a")
                        detail_link = link_element.get_attribute("href")
                    except NoSuchElementException:
                        print(f"  Row {idx}: No detail link found")
                        continue
                    
                    row_data = {
                        "sr_no": sr_no,
                        "state": state,
                        "scheme_name": scheme_name if scheme_name else "Not Specified",
                        "target_group": target_group if target_group else "Not Specified",
                        "sector": sector,
                        "detail_link": detail_link
                    }
                    
                    rows_data.append(row_data)
                    print(f"  Row {idx}: ✓ {state} - {scheme_name if scheme_name else 'Not Specified'}")
                    
                except Exception as e:
                    print(f"  Error processing row {idx}: {str(e)}")
                    continue
            
            print(f"Page {page_num}: Extracted {len(rows_data)} enterprise schemes\n")
            
        except Exception as e:
            print(f"Error extracting rows from page {page_num}: {str(e)}")
        
        return rows_data
    
    def has_next_page(self):
        """Check if the Next button is available and enabled"""
        try:
            next_button = self.driver.find_element(By.ID, "example_next")
            # Check if the button has 'disabled' class
            classes = next_button.get_attribute("class")
            return "disabled" not in classes
        except NoSuchElementException:
            return False
    
    def click_next_page(self):
        """Click the Next button to go to the next page"""
        try:
            next_button = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.ID, "example_next"))
            )
            next_button.click()
            
            # Wait for the page to load
            time.sleep(2)
            
            # Wait for the table to be ready
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "#example tbody tr"))
            )
            
            return True
        except Exception as e:
            print(f"Error clicking next page: {str(e)}")
            return False
    
    def extract_all_table_rows(self):
        """Extract rows from all pages by handling pagination"""
        all_rows_data = []
        page_num = 1
        
        print("Starting pagination and extraction...")
        print("=" * 80 + "\n")
        
        while True:
            print(f"Processing Page {page_num}")
            print("-" * 40)
            
            # Extract rows from current page
            page_rows = self.extract_current_page_rows(page_num)
            all_rows_data.extend(page_rows)
            
            # Check if there's a next page
            if self.has_next_page():
                print(f"✓ Page {page_num} complete. Moving to next page...\n")
                if self.click_next_page():
                    page_num += 1
                else:
                    print("Failed to click next page. Stopping pagination.")
                    break
            else:
                print(f"✓ Page {page_num} complete. No more pages.\n")
                break
        
        print("=" * 80)
        print(f"Total enterprise schemes extracted from all pages: {len(all_rows_data)}")
        print("=" * 80 + "\n")
        
        return all_rows_data
    
    def extract_scheme_details(self, detail_url):
        """Extract detailed information from the scheme detail page"""
        try:
            print(f"  Fetching details from: {detail_url}")
            self.driver.get(detail_url)
            
            # Wait for page to load
            time.sleep(2)
            
            # Try to find the detail container
            # The structure may vary, so we'll try multiple approaches
            details = {}
            
            try:
                # Wait for the page content to load
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
                
                # Extract all text from the page body
                # This is a general approach - you may need to adjust based on the actual page structure
                page_text = self.driver.find_element(By.TAG_NAME, "body").text
                
                # Try to find specific sections if they exist
                # Look for common headings/labels
                try:
                    # Look for any structured information
                    # This might need adjustment based on actual page structure
                    content_divs = self.driver.find_elements(By.CSS_SELECTOR, "div.content, div.details, div.scheme-details, section")
                    
                    if content_divs:
                        for div in content_divs:
                            div_text = div.text.strip()
                            if len(div_text) > 50:  # Substantial content
                                details["full_description"] = div_text
                                break
                    
                    if "full_description" not in details:
                        # Fallback to body text
                        details["full_description"] = page_text
                    
                except Exception as e:
                    details["full_description"] = page_text
                
                # Try to extract specific fields if they have labels
                try:
                    # Look for common labels
                    labels = ["objective", "eligibility", "benefits", "procedure", "contact", "details"]
                    
                    for label in labels:
                        try:
                            # Try to find elements with these labels
                            elements = self.driver.find_elements(By.XPATH, f"//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{label}')]")
                            if elements:
                                for elem in elements:
                                    # Try to get the next sibling or parent's text
                                    parent = elem.find_element(By.XPATH, "./..")
                                    if parent and parent.text:
                                        details[label] = parent.text.strip()
                                        break
                        except:
                            continue
                except:
                    pass
                
            except Exception as e:
                print(f"  Error extracting structured details: {str(e)}")
                details["error"] = str(e)
            
            return details
            
        except Exception as e:
            print(f"  Error loading detail page: {str(e)}")
            return {"error": str(e)}
    
    def extract_all_schemes(self):
        """Main method to extract all schemes"""
        print("Starting MSME Schemes Extraction...")
        print("=" * 80)
        
        # Setup driver
        self.setup_driver()
        
        try:
            # Navigate to the schemes page
            print(f"\nNavigating to: {self.schemes_url}")
            self.driver.get(self.schemes_url)
            
            # Wait for table to load
            if not self.wait_for_table_load():
                print("Failed to load table")
                return
            
            print("Table loaded successfully\n")
            
            # Set entries per page to 100
            if not self.set_entries_per_page(100):
                print("Failed to set entries per page. Continuing with default...")
            
            # Extract all enterprise scheme rows from all pages
            rows_data = self.extract_all_table_rows()
            
            if not rows_data:
                print("No enterprise schemes found!")
                return
            
            # Extract details for each scheme
            print("=" * 80)
            print("Extracting detailed information for each scheme...")
            print("=" * 80 + "\n")
            
            for idx, row in enumerate(rows_data, 1):
                print(f"[{idx}/{len(rows_data)}] Processing: {row['state']} - {row['scheme_name']}")
                
                # Extract scheme details
                scheme_details = self.extract_scheme_details(row['detail_link'])
                
                # Combine row data with details
                complete_scheme = {
                    "sr_no": row["sr_no"],
                    "state": row["state"],
                    "scheme_name": row["scheme_name"],
                    "target_group": row["target_group"],
                    "sector": row["sector"],
                    "detail_url": row["detail_link"],
                    "details": scheme_details
                }
                
                self.schemes_data.append(complete_scheme)
                print(f"  ✓ Details extracted successfully\n")
                
                # Small delay to be respectful to the server
                time.sleep(1)
            
            print("=" * 80)
            print(f"Extraction complete! Total schemes extracted: {len(self.schemes_data)}")
            print("=" * 80)
            
        except Exception as e:
            print(f"Error during extraction: {str(e)}")
        
        finally:
            # Close the driver
            if self.driver:
                self.driver.quit()
    
    def save_to_json(self, filename="msme_schemes.json"):
        """Save extracted data to JSON file"""
        if not self.schemes_data:
            print("No data to save!")
            return
        
        output = {
            "extraction_date": datetime.now().isoformat(),
            "total_schemes": len(self.schemes_data),
            "schemes": self.schemes_data
        }
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(output, f, indent=2, ensure_ascii=False)
            print(f"\n✓ Data saved to {filename}")
            print(f"  Total schemes: {len(self.schemes_data)}")
        except Exception as e:
            print(f"Error saving to JSON: {str(e)}")


def main():
    """Main execution function"""
    extractor = MSMESchemeExtractor()
    
    # Extract all schemes
    extractor.extract_all_schemes()
    
    # Save to JSON
    extractor.save_to_json("msme_schemes.json")


if __name__ == "__main__":
    main()

