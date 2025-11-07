"""
MyScheme Business Schemes Extractor
Extracts scheme information from myscheme.gov.in Business & Entrepreneurship category
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import json
import time
from datetime import datetime
from urllib.parse import urljoin


class MySchemeScraper:
    def __init__(self, base_url="https://www.myscheme.gov.in"):
        self.base_url = base_url
        self.category_url = f"{base_url}/search/ministry/Ministry%20Of%20Micro,%20Small%20and%20Medium%20Enterprises"
        self.driver = None
        self.schemes_data = []
        
    def setup_driver(self):
        """Initialize Chrome driver with options"""
        options = webdriver.ChromeOptions()
        options.add_argument('--start-maximized')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        # Uncomment the line below to run in headless mode
        # options.add_argument('--headless')
        
        self.driver = webdriver.Chrome(options=options)
        self.driver.implicitly_wait(10)
        
    def wait_for_page_load(self, timeout=20):
        """Wait for the page to fully load (React/Next.js content)"""
        try:
            # Wait for the main container to be present
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.TAG_NAME, "main"))
            )
            # Wait a bit more for React to render
            time.sleep(3)
            return True
        except TimeoutException:
            print("Timeout waiting for page to load")
            return False
    
    def handle_cookies_modals(self):
        """Handle cookie consent or modal dialogs if they appear"""
        try:
            # Wait a moment for modals to appear
            time.sleep(2)
            
            # Try to find and close common modal/cookie elements
            close_selectors = [
                "button[aria-label*='Close']",
                "button[aria-label*='close']",
                ".modal-close",
                ".cookie-close",
                "button:contains('Accept')",
                "button:contains('Close')"
            ]
            
            for selector in close_selectors:
                try:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if element.is_displayed():
                        element.click()
                        time.sleep(1)
                        break
                except:
                    continue
        except Exception as e:
            # Silently continue if no modals found
            pass
    
    def extract_scheme_list(self):
        """Extract all schemes from the list page"""
        schemes = []
        
        try:
            print("Extracting schemes from list page...")
            
            # Wait for the schemes container to load
            try:
                schemes_container = WebDriverWait(self.driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, "/html/body/div[1]/div/main/div/div[5]/div[2]"))
                )
            except TimeoutException:
                # Try alternative selector
                try:
                    schemes_container = WebDriverWait(self.driver, 20).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "main div > div"))
                    )
                except TimeoutException:
                    print("Could not find schemes container")
                    return schemes
            
            # Find all scheme cards
            # The scheme cards have class "p-4 lg:p-8 w-full" 
            # Try multiple selectors to be robust
            scheme_cards = []
            
            # First try: Look for divs with both p-4 and w-full classes
            try:
                all_divs = schemes_container.find_elements(By.TAG_NAME, "div")
                for div in all_divs:
                    classes = div.get_attribute('class') or ''
                    if 'p-4' in classes or 'lg:p-8' in classes or 'p-8' in classes:
                        # Check if it contains a scheme link
                        try:
                            div.find_element(By.CSS_SELECTOR, "a[href*='/schemes/']")
                            scheme_cards.append(div)
                        except:
                            continue
            except:
                pass
            
            # Fallback: Look for divs containing scheme links
            if not scheme_cards:
                try:
                    scheme_links = schemes_container.find_elements(By.CSS_SELECTOR, "a[href*='/schemes/']")
                    for link in scheme_links:
                        # Get parent container
                        parent = link.find_element(By.XPATH, "./ancestor::div[contains(@class, 'p-4') or contains(@class, 'p-8')]")
                        if parent and parent not in scheme_cards:
                            scheme_cards.append(parent)
                except:
                    pass
            
            # Last resort: Find by structure
            if not scheme_cards:
                scheme_cards = schemes_container.find_elements(
                    By.CSS_SELECTOR,
                    "div[class*='p-']"
                )
            
            print(f"Found {len(scheme_cards)} potential scheme cards")
            
            for idx, card in enumerate(scheme_cards, 1):
                try:
                    scheme_data = self._extract_scheme_card_data(card, idx)
                    if scheme_data:
                        schemes.append(scheme_data)
                        print(f"  [{idx}] ✓ {scheme_data.get('scheme_name', 'Unknown')[:50]}")
                except Exception as e:
                    print(f"  [{idx}] ✗ Error extracting scheme: {str(e)}")
                    continue
            
            print(f"Successfully extracted {len(schemes)} schemes from list page\n")
            
        except Exception as e:
            print(f"Error extracting scheme list: {str(e)}")
        
        return schemes
    
    def _extract_scheme_card_data(self, card_element, index):
        """Extract data from a single scheme card element"""
        try:
            scheme_data = {}
            
            # Extract scheme name and URL
            try:
                link_element = card_element.find_element(
                    By.CSS_SELECTOR, 
                    "a[href*='/schemes/'], h2 a, a[class*='text-lg'], a[class*='text-[22px]']"
                )
                scheme_data['scheme_name'] = link_element.text.strip()
                href = link_element.get_attribute('href')
                if href:
                    if href.startswith('/'):
                        scheme_data['scheme_url'] = urljoin(self.base_url, href)
                    else:
                        scheme_data['scheme_url'] = href
                else:
                    return None
            except NoSuchElementException:
                # Try alternative selector
                try:
                    scheme_name_elem = card_element.find_element(By.CSS_SELECTOR, "h2, h1, [id^='scheme-name']")
                    scheme_data['scheme_name'] = scheme_name_elem.text.strip()
                    
                    # Try to find link separately
                    link_elem = card_element.find_element(By.TAG_NAME, "a")
                    href = link_elem.get_attribute('href')
                    scheme_data['scheme_url'] = urljoin(self.base_url, href) if href else None
                except:
                    return None
            
            # Extract ministry
            try:
                # Look for h2 or h3 with ministry name
                ministry_element = card_element.find_element(
                    By.XPATH,
                    ".//h2[contains(@class, 'raven') or contains(@class, 'ministry') or contains(text(), 'Ministry')] | .//h3[contains(@class, 'raven') or contains(@class, 'ministry') or contains(text(), 'Ministry')]"
                )
                scheme_data['ministry'] = ministry_element.text.strip()
            except:
                # Try alternative selectors
                try:
                    ministry_elem = card_element.find_element(
                        By.XPATH,
                        ".//h2 | .//h3"
                    )
                    text = ministry_elem.text.strip()
                    if 'Ministry' in text or 'Department' in text:
                        scheme_data['ministry'] = text
                    else:
                        scheme_data['ministry'] = None
                except:
                    scheme_data['ministry'] = None
            
            # Extract description
            try:
                desc_element = card_element.find_element(
                    By.CSS_SELECTOR,
                    "span[aria-label*='description'], span[class*='line-clamp'], p"
                )
                scheme_data['description'] = desc_element.text.strip()
            except:
                scheme_data['description'] = None
            
            # Extract tags
            tags = []
            try:
                # Tags are in divs with role="button" and aria-label containing "Filter by tag"
                tag_elements = card_element.find_elements(
                    By.CSS_SELECTOR,
                    "div[role='button'][aria-label*='Filter by tag'], div[role='button'][title], div[aria-label*='tag']"
                )
                for tag_elem in tag_elements:
                    # Get text from span inside or from the div itself
                    try:
                        tag_span = tag_elem.find_element(By.TAG_NAME, "span")
                        tag_text = tag_span.text.strip()
                    except:
                        tag_text = tag_elem.text.strip()
                    
                    if tag_text and tag_text not in tags:
                        tags.append(tag_text)
            except:
                pass
            
            scheme_data['tags'] = tags
            
            # Validate that we have at least scheme name and URL
            if not scheme_data.get('scheme_name') or not scheme_data.get('scheme_url'):
                return None
            
            return scheme_data
            
        except Exception as e:
            print(f"    Error in _extract_scheme_card_data: {str(e)}")
            return None
    
    def check_pagination(self):
        """Check if pagination exists and return pagination info"""
        try:
            # Look for the next page SVG button within the pagination container
            # The pagination is in a <ul> with class "list-none flex flex-wrap items-center justify-center"
            # The next button SVG has path data: "M6.23 20.23L8 22l10-10L8 2 6.23 3.77 14.46 12z"
            # Enabled state: class "ml-2 text-darkblue-900 dark:text-white cursor-pointer"
            # Disabled state: class with "opacity-50 !cursor-not-allowed"
            
            try:
                # First, try to find the pagination container
                pagination_container = None
                try:
                    pagination_container = self.driver.find_element(
                        By.XPATH,
                        "//ul[contains(@class, 'list-none') and contains(@class, 'flex') and contains(@class, 'items-center')]"
                    )
                except:
                    # Fallback: look for any ul containing pagination elements
                    try:
                        pagination_container = self.driver.find_element(
                            By.XPATH,
                            "//ul[.//li[contains(@class, 'rounded-full')] or .//svg[@viewBox='0 0 24 24']]"
                        )
                    except:
                        pass
                
                # Find all SVG elements with the next arrow path
                next_svgs = self.driver.find_elements(
                    By.XPATH,
                    "//svg[@viewBox='0 0 24 24']//path[@d='M6.23 20.23L8 22l10-10L8 2 6.23 3.77 14.46 12z']"
                )
                
                # If found, check each one to see if it's enabled
                for path_element in next_svgs:
                    try:
                        # Get the parent SVG element
                        svg_element = path_element.find_element(By.XPATH, "./ancestor::svg[1]")
                        
                        # Get classes from SVG and check all ancestors
                        svg_class = svg_element.get_attribute('class') or ''
                        
                        # Check if disabled - look for opacity-50 or cursor-not-allowed
                        is_disabled = False
                        
                        # Check SVG itself
                        if 'opacity-50' in svg_class or 'cursor-not-allowed' in svg_class:
                            is_disabled = True
                        else:
                            # Check parent elements up the tree
                            current = svg_element
                            for _ in range(5):  # Check up to 5 levels up
                                try:
                                    parent = current.find_element(By.XPATH, "./parent::*")
                                    parent_class = parent.get_attribute('class') or ''
                                    if 'opacity-50' in parent_class or 'cursor-not-allowed' in parent_class:
                                        is_disabled = True
                                        break
                                    current = parent
                                except:
                                    break
                        
                        # If not disabled and visible, this is our next button
                        if not is_disabled:
                            # Try to find clickable parent or use SVG directly
                            try:
                                # Look for button, clickable div, or anchor parent
                                clickable_parent = svg_element.find_element(
                                    By.XPATH,
                                    "./ancestor::button[1] | ./ancestor::div[contains(@class, 'cursor-pointer')][1] | ./ancestor::a[1] | ./ancestor::*[contains(@class, 'cursor-pointer')][1]"
                                )
                                if clickable_parent.is_displayed():
                                    return True, clickable_parent
                            except:
                                # If SVG itself is clickable, use it
                                if svg_element.is_displayed() and 'cursor-pointer' in svg_class:
                                    return True, svg_element
                                
                                # Try clicking the SVG directly
                                if svg_element.is_displayed():
                                    return True, svg_element
                    except:
                        continue
                
                # Fallback: Try CSS selectors for SVG with cursor-pointer and without disabled classes
                try:
                    all_svgs = self.driver.find_elements(
                        By.CSS_SELECTOR,
                        "svg[viewBox='0 0 24 24']"
                    )
                    
                    for svg in all_svgs:
                        svg_class = svg.get_attribute('class') or ''
                        # Check if it has cursor-pointer and doesn't have disabled classes
                        if 'cursor-pointer' in svg_class and 'opacity-50' not in svg_class and 'cursor-not-allowed' not in svg_class:
                            # Verify it's the next button by checking the path
                            try:
                                path = svg.find_element(By.XPATH, ".//path[@d='M6.23 20.23L8 22l10-10L8 2 6.23 3.77 14.46 12z']")
                                if svg.is_displayed():
                                    return True, svg
                            except:
                                continue
                except:
                    pass
                
                return False, None
                    
            except NoSuchElementException:
                return False, None
        except Exception as e:
            print(f"    Error checking pagination: {str(e)}")
            return False, None
    
    def handle_pagination(self, schemes_list):
        """Handle pagination if it exists"""
        all_schemes = schemes_list.copy()
        page_num = 1
        
        print("Checking for pagination...")
        has_pagination, next_button = self.check_pagination()
        
        if not has_pagination:
            print("No pagination found. Processing single page.\n")
            return all_schemes
        
        print("Pagination detected. Processing all pages...\n")
        print(f"Page 1: Extracted {len(schemes_list)} schemes\n")
        
        while True:
            try:
                # Check if there's a next page before clicking
                has_pagination, next_button = self.check_pagination()
                if not has_pagination:
                    print("Reached last page.\n")
                    break
                
                page_num += 1
                print(f"Processing page {page_num}...")
                
                # Scroll to the pagination element to ensure it's visible
                try:
                    self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", next_button)
                    time.sleep(1)
                except:
                    pass
                
                # Store current page content to detect when it changes
                try:
                    schemes_container = self.driver.find_element(
                        By.XPATH, "/html/body/div[1]/div/main/div/div[5]/div[2]"
                    )
                    current_page_content = schemes_container.text[:100] if schemes_container else ""
                except:
                    current_page_content = ""
                
                # Click next button using JavaScript if regular click doesn't work
                try:
                    next_button.click()
                except:
                    try:
                        self.driver.execute_script("arguments[0].click();", next_button)
                    except Exception as e:
                        print(f"    Error clicking next button: {str(e)}")
                        break
                
                # Wait for page to load - wait for schemes container to update
                print("    Waiting for page to load...")
                time.sleep(2)
                
                # Wait for the page content to actually change
                max_wait_time = 15
                wait_interval = 0.5
                waited = 0
                page_changed = False
                
                while waited < max_wait_time:
                    try:
                        schemes_container = self.driver.find_element(
                            By.XPATH, "/html/body/div[1]/div/main/div/div[5]/div[2]"
                        )
                        new_page_content = schemes_container.text[:100] if schemes_container else ""
                        
                        if new_page_content != current_page_content and new_page_content:
                            page_changed = True
                            break
                    except:
                        pass
                    
                    time.sleep(wait_interval)
                    waited += wait_interval
                
                if not page_changed:
                    print("    ⚠ Page content did not change after clicking next, but continuing...")
                
                # Additional wait for React to render
                time.sleep(2)
                
                # Extract schemes from new page
                page_schemes = self.extract_scheme_list()
                if page_schemes:
                    all_schemes.extend(page_schemes)
                    print(f"Page {page_num}: Extracted {len(page_schemes)} schemes\n")
                else:
                    print(f"Page {page_num}: No schemes found. Stopping pagination.\n")
                    break
                    
            except Exception as e:
                print(f"Error handling pagination on page {page_num}: {str(e)}")
                import traceback
                traceback.print_exc()
                break
        
        print(f"Pagination complete. Total schemes collected: {len(all_schemes)}\n")
        return all_schemes
    
    def extract_scheme_details(self, scheme_url):
        """Extract detailed information from a scheme's detail page"""
        details = {}
        
        try:
            print(f"  Fetching details from: {scheme_url}")
            self.driver.get(scheme_url)
            
            # Wait for page to load
            if not self.wait_for_page_load():
                print("    ✗ Timeout waiting for page to load")
                return None
            
            # Handle any modals
            self.handle_cookies_modals()
            
            # Extract all sections
            details['details'] = self._extract_details_section()
            details['benefits'] = self._extract_benefits_section()
            details['eligibility'] = self._extract_eligibility_section()
            details['application_process'] = self._extract_application_process_section()
            details['documents_required'] = self._extract_documents_required_section()
            details['faqs'] = self._extract_faqs_section()
            details['sources'] = self._extract_sources_section()
            
            # Extract ministry from detail page (to verify)
            try:
                ministry_elem = self.driver.find_element(
                    By.CSS_SELECTOR,
                    "h3.text-raven, h3[class*='raven'], h3:contains('Ministry')"
                )
                details['ministry_detail_page'] = ministry_elem.text.strip()
            except:
                details['ministry_detail_page'] = None
            
            print("    ✓ Details extracted successfully")
            return details
            
        except Exception as e:
            print(f"    ✗ Error extracting scheme details: {str(e)}")
            return None
    
    def _extract_details_section(self):
        """Extract content from the Details section"""
        try:
            details_section = self.driver.find_element(By.ID, "details")
            
            # Get the content div - it's in a following sibling with class containing markdown
            try:
                content_div = details_section.find_element(
                    By.XPATH,
                    "./following-sibling::div//div[contains(@class, 'markdown-options') or @data-slate-editor='true']"
                )
                return self._clean_text(content_div.text)
            except:
                # Try simpler approach
                try:
                    content_div = details_section.find_element(
                        By.XPATH,
                        "./following-sibling::div[1]"
                    )
                    return self._clean_text(content_div.text)
                except:
                    # Fallback: get all text from details section and its siblings
                    return self._clean_text(details_section.text)
        except:
            return None
    
    def _extract_benefits_section(self):
        """Extract content from the Benefits section"""
        try:
            benefits_section = self.driver.find_element(By.ID, "benefits")
            try:
                content_div = benefits_section.find_element(
                    By.XPATH,
                    "./following-sibling::div//div[contains(@class, 'markdown-options') or @data-slate-editor='true']"
                )
                return self._clean_text(content_div.text)
            except:
                try:
                    content_div = benefits_section.find_element(
                        By.XPATH,
                        "./following-sibling::div[1]"
                    )
                    return self._clean_text(content_div.text)
                except:
                    return self._clean_text(benefits_section.text)
        except:
            return None
    
    def _extract_eligibility_section(self):
        """Extract content from the Eligibility section"""
        try:
            eligibility_section = self.driver.find_element(By.ID, "eligibility")
            try:
                content_div = eligibility_section.find_element(
                    By.XPATH,
                    "./following-sibling::div//div[contains(@class, 'markdown-options') or @data-slate-editor='true']"
                )
                return self._clean_text(content_div.text)
            except:
                try:
                    content_div = eligibility_section.find_element(
                        By.XPATH,
                        "./following-sibling::div[1]"
                    )
                    return self._clean_text(content_div.text)
                except:
                    return self._clean_text(eligibility_section.text)
        except:
            return None
    
    def _extract_application_process_section(self):
        """Extract content from the Application Process section"""
        process_data = {}
        
        try:
            app_process_section = self.driver.find_element(By.ID, "application-process")
            
            # Check for tabs (Online/Offline)
            try:
                tabs = app_process_section.find_elements(
                    By.CSS_SELECTOR,
                    "div[class*='tab'], div:contains('Online'), div:contains('Offline')"
                )
                
                if tabs:
                    process_data['has_tabs'] = True
                    process_data['methods'] = []
                    
                    for tab in tabs:
                        method_name = tab.text.strip()
                        if method_name in ['Online', 'Offline']:
                            # Click tab to see content
                            tab.click()
                            time.sleep(1)
                            
                            # Get content
                            try:
                                content_div = app_process_section.find_element(
                                    By.XPATH,
                                    ".//div[contains(@class, 'markdown') or contains(@class, 'slate')]"
                                )
                                process_data['methods'].append({
                                    'method': method_name,
                                    'content': self._clean_text(content_div.text)
                                })
                            except:
                                process_data['methods'].append({
                                    'method': method_name,
                                    'content': None
                                })
                else:
                    # No tabs, just extract content
                    content_div = app_process_section.find_element(
                        By.XPATH,
                        "./following-sibling::div[1]//div[contains(@class, 'markdown') or contains(@class, 'slate')]"
                    )
                    process_data['content'] = self._clean_text(content_div.text)
                    process_data['has_tabs'] = False
            except:
                # Fallback: just get all text
                process_data['content'] = self._clean_text(app_process_section.text)
                process_data['has_tabs'] = False
                
        except:
            process_data = None
        
        return process_data
    
    def _extract_documents_required_section(self):
        """Extract content from the Documents Required section"""
        try:
            docs_section = self.driver.find_element(By.ID, "documents-required")
            try:
                content_div = docs_section.find_element(
                    By.XPATH,
                    "./following-sibling::div//div[contains(@class, 'markdown-options') or @data-slate-editor='true']"
                )
                return self._clean_text(content_div.text)
            except:
                try:
                    content_div = docs_section.find_element(
                        By.XPATH,
                        "./following-sibling::div[1]"
                    )
                    return self._clean_text(content_div.text)
                except:
                    return self._clean_text(docs_section.text)
        except:
            return None
    
    def _extract_faqs_section(self):
        """Extract FAQs from the FAQs section"""
        faqs = []
        
        try:
            faqs_section = self.driver.find_element(By.ID, "faqs")
            
            # Find all FAQ items (accordion format)
            # Looking for divs with class py-4 that contain questions
            faq_items = faqs_section.find_elements(
                By.CSS_SELECTOR,
                "div.py-4"
            )
            
            for item in faq_items:
                try:
                    # Find question - look for p with font-bold class
                    try:
                        question_elem = item.find_element(
                            By.CSS_SELECTOR,
                            "p.font-bold"
                        )
                        question = question_elem.text.strip()
                    except:
                        # Try alternative selector
                        try:
                            question_elem = item.find_element(
                                By.CSS_SELECTOR,
                                "p[class*='font-bold'], h4, h5"
                            )
                            question = question_elem.text.strip()
                        except:
                            continue
                    
                    if not question:
                        continue
                    
                    # Check if answer is hidden (accordion collapsed)
                    try:
                        answer_div = item.find_element(
                            By.CSS_SELECTOR,
                            "div.hidden, div[class*='hidden']"
                        )
                        # Click to expand
                        clickable = item.find_element(By.CSS_SELECTOR, "div.cursor-pointer, div[class*='cursor-pointer']")
                        if clickable:
                            clickable.click()
                            time.sleep(0.5)
                    except:
                        # Answer might already be visible
                        pass
                    
                    # Find answer
                    try:
                        answer_elem = item.find_element(
                            By.CSS_SELECTOR,
                            "div.markdown-options, div[class*='markdown'], p.text-base, div.rounded-b"
                        )
                        answer = self._clean_text(answer_elem.text)
                    except:
                        # Try to get any text after the question
                        try:
                            all_text = item.text
                            if question in all_text:
                                answer = self._clean_text(all_text.replace(question, "").strip())
                            else:
                                answer = None
                        except:
                            answer = None
                    
                    if question and answer:
                        faqs.append({
                            'question': question,
                            'answer': answer
                        })
                except Exception as e:
                    # Skip this FAQ if there's an error
                    continue
                    
        except Exception as e:
            # If FAQs section not found or error, return None
            pass
        
        return faqs if faqs else None
    
    def _extract_sources_section(self):
        """Extract sources and references from the Sources section"""
        sources = []
        
        try:
            sources_section = self.driver.find_element(By.ID, "sources")
            
            # Find all links
            links = sources_section.find_elements(By.CSS_SELECTOR, "a[href]")
            
            for link in links:
                href = link.get_attribute('href')
                text = link.text.strip()
                if href:
                    sources.append({
                        'text': text if text else 'Source',
                        'url': href
                    })
        except:
            pass
        
        return sources if sources else None
    
    def _clean_text(self, text):
        """Clean and normalize extracted text"""
        if not text:
            return None
        
        # Remove extra whitespace
        lines = [line.strip() for line in text.split('\n')]
        cleaned = '\n'.join([line for line in lines if line])
        
        return cleaned if cleaned else None
    
    def extract_all_schemes(self):
        """Main method to extract all schemes and their details"""
        print("Starting MyScheme Business Schemes Extraction...")
        print("=" * 80)
        
        # Setup driver
        self.setup_driver()
        
        try:
            # Navigate to category page
            print(f"\nNavigating to: {self.category_url}")
            self.driver.get(self.category_url)
            
            # Wait for page to load
            if not self.wait_for_page_load():
                print("Failed to load page")
                return
            
            # Handle cookies/modals
            self.handle_cookies_modals()
            
            # Extract scheme list
            schemes_list = self.extract_scheme_list()
            
            if not schemes_list:
                print("No schemes found on list page!")
                return
            
            # Handle pagination
            all_schemes = self.handle_pagination(schemes_list)
            
            print("=" * 80)
            print(f"Total schemes to process: {len(all_schemes)}")
            print("=" * 80 + "\n")
            
            # Extract details for each scheme
            print("Extracting detailed information for each scheme...")
            print("=" * 80 + "\n")
            
            for idx, scheme in enumerate(all_schemes, 1):
                print(f"[{idx}/{len(all_schemes)}] Processing: {scheme.get('scheme_name', 'Unknown')[:60]}")
                
                # Extract scheme details
                scheme_details = self.extract_scheme_details(scheme.get('scheme_url'))
                
                if scheme_details:
                    # Combine list data with details
                    complete_scheme = {
                        "scheme_name": scheme.get('scheme_name'),
                        "scheme_url": scheme.get('scheme_url'),
                        "ministry": scheme.get('ministry'),
                        "description": scheme.get('description'),
                        "tags": scheme.get('tags', []),
                        "details": scheme_details.get('details'),
                        "benefits": scheme_details.get('benefits'),
                        "eligibility": scheme_details.get('eligibility'),
                        "application_process": scheme_details.get('application_process'),
                        "documents_required": scheme_details.get('documents_required'),
                        "faqs": scheme_details.get('faqs'),
                        "sources": scheme_details.get('sources')
                    }
                    
                    self.schemes_data.append(complete_scheme)
                    print(f"  ✓ Complete\n")
                else:
                    # Still add scheme with basic info if details extraction fails
                    complete_scheme = {
                        "scheme_name": scheme.get('scheme_name'),
                        "scheme_url": scheme.get('scheme_url'),
                        "ministry": scheme.get('ministry'),
                        "description": scheme.get('description'),
                        "tags": scheme.get('tags', []),
                        "details": None,
                        "benefits": None,
                        "eligibility": None,
                        "application_process": None,
                        "documents_required": None,
                        "faqs": None,
                        "sources": None,
                        "error": "Failed to extract details"
                    }
                    self.schemes_data.append(complete_scheme)
                    print(f"  ⚠ Added with basic info only\n")
                
                # Small delay to be respectful to the server
                time.sleep(2)
            
            print("=" * 80)
            print(f"Extraction complete! Total schemes extracted: {len(self.schemes_data)}")
            print("=" * 80)
            
        except Exception as e:
            print(f"Error during extraction: {str(e)}")
            import traceback
            traceback.print_exc()
        
        finally:
            # Close the driver
            if self.driver:
                self.driver.quit()
    
    def save_to_json(self, filename="myscheme_business_schemes.json"):
        """Save extracted data to JSON file"""
        if not self.schemes_data:
            print("No data to save!")
            return
        
        output = {
            "extraction_date": datetime.now().isoformat(),
            "source_url": self.category_url,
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
    scraper = MySchemeScraper()
    
    # Extract all schemes
    scraper.extract_all_schemes()
    
    # Save to JSON
    scraper.save_to_json("./data/myscheme_msme_schemes.json")


if __name__ == "__main__":
    main()

