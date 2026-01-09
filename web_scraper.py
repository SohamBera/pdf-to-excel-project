"""
Web scraper for manchtech.com - FIXED VERSION with better debugging
"""
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
import time
import os


class ManchtechScraper:
    def __init__(self, username, password):
        self.username = username
        self.password = password
        self.base_url = "https://manchtech.com"
        self.logged_in = False
        
        chrome_options = Options()
        # chrome_options.add_argument('--headless')  # Uncomment for headless mode
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        
        # Set download directory
        import platform
        if platform.system() == "Windows":
            download_dir = os.path.join(os.environ["USERPROFILE"], "Downloads")
        else:
            download_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        
        prefs = {
            "download.default_directory": download_dir,
            "download.prompt_for_download": False,
            "plugins.always_open_pdf_externally": True
        }
        chrome_options.add_experimental_option("prefs", prefs)
        
        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, 30)
        except Exception as e:
            raise Exception(f"Failed to initialize Chrome driver: {str(e)}")
    
    def login(self):
        """Login to manchtech.com"""
        try:
            print(f"🔐 Logging in to {self.base_url}...")
            
            login_url = f"{self.base_url}/login"
            self.driver.get(login_url)
            time.sleep(5)
            
            # Fill credentials
            username_field = self.wait.until(
                EC.presence_of_element_located((By.NAME, "userName"))
            )
            username_field.clear()
            username_field.send_keys(self.username)
            time.sleep(1)
            
            password_field = self.driver.find_element(By.NAME, "password")
            password_field.clear()
            password_field.send_keys(self.password)
            time.sleep(1)
            
            # Click login
            login_button = self.driver.find_element(By.ID, "loginButton")
            login_button.click()
            time.sleep(8)
            
            # Verify login
            if "1stParty.html" in self.driver.current_url:
                self.logged_in = True
                print("  ✅ Login successful!")
                return True
            else:
                raise Exception("Login verification failed")
                
        except Exception as e:
            self.driver.save_screenshot("login_error.png")
            raise Exception(f"Login error: {str(e)}")
    
    def get_pending_transactions(self):
        """Get all pending MDM approval transactions"""
        
        if not self.logged_in:
            raise Exception("Not logged in")
        
        try:
            print("📋 Fetching pending transactions...")
            
            self.driver.get(f"{self.base_url}/1stParty.html")
            time.sleep(8)
            
            # Click "My Approval Requests" tab
            try:
                approval_tab = self.driver.find_element(
                    By.XPATH, 
                    "//a[contains(text(), 'My Approval Requests') or contains(text(), 'Approval')]"
                )
                self.driver.execute_script("arguments[0].click();", approval_tab)
                print("  ✅ Clicked 'My Approval Requests' tab")
            except Exception as e:
                raise Exception(f"Could not click approval tab: {str(e)}")
            
            time.sleep(10)
            self.driver.save_screenshot("approval_list.png")
            
            # Find pending transactions
            pending_transactions = []
            
            table = self.wait.until(
                EC.presence_of_element_located((By.ID, "table-data-body"))
            )
            
            rows = table.find_elements(By.TAG_NAME, "tr")
            print(f"  📊 Found {len(rows)} rows")
            
            for idx, row in enumerate(rows):
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if len(cells) < 3:
                        continue
                    
                    # Get status from last cell
                    status_cell = cells[-1]
                    status_text = status_cell.get_attribute("title") or status_cell.text.strip()
                    
                    # Check for MDM pending status
                    if "PENDING" in status_text.upper() and "MDM" in status_text.upper():
                        # Get transaction ID (numeric column)
                        transaction_id = "UNKNOWN"
                        for cell in cells:
                            text = cell.text.strip()
                            if text.isdigit() and len(text) >= 7:
                                transaction_id = text
                                break
                    
                        pending_transactions.append({
                            'transaction_id': transaction_id,
                            'status': status_text,
                            'row_element': row
                        })
                        
                        print(f"  ✅ Found: {transaction_id} - {status_text}")
                        
                except Exception as e:
                    continue
            
            print(f"✅ Found {len(pending_transactions)} pending transaction(s)")
            return pending_transactions
            
        except Exception as e:
            self.driver.save_screenshot("get_pending_error.png")
            raise Exception(f"Error fetching transactions: {str(e)}")
    
    def download_customer_creation_pdf(self, row_element, save_folder):
        """
        Download Customer Creation PDF from transaction
        """
        try:
            print(f"  📄 Opening transaction...")
            
            # Click transaction row to open popup
            self.driver.execute_script("arguments[0].scrollIntoView(true);", row_element)
            time.sleep(1)
            
            try:
                row_element.click()
            except:
                self.driver.execute_script("arguments[0].click();", row_element)
            
            print("    ✅ Opened transaction popup")
            time.sleep(6)
            self.driver.save_screenshot("transaction_popup.png")
            
            # Wait for Document List section
            self.wait.until(
                EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Document List')]"))
            )
            print("    ✅ Document List visible")
            
            # The Document List is NOT a table - it's a div/list structure!
            # Look for the section containing "Customer Creation" text with action icons
            
            print("    🔍 Looking for Document List section...")
            
            # Find all elements containing "Customer Creation" text
            customer_creation_elements = self.driver.find_elements(By.XPATH,
                "//*[contains(text(), 'Customer Creation')]"
            )
            
            print(f"    📊 Found {len(customer_creation_elements)} elements with 'Customer Creation' text")
            
            # Find the one that has action icons nearby
            doc_row = None
            for elem in customer_creation_elements:
                # Get parent container
                parent = elem.find_element(By.XPATH, "./ancestor::*[1]")
                
                # Check if this parent or its siblings have icons
                icons_nearby = parent.find_elements(By.XPATH, 
                    ".//i | .//img | .//svg | " +
                    "./following-sibling::*//*[self::i or self::img or self::svg] | " +
                    "./preceding-sibling::*//*[self::i or self::img or self::svg]"
                )
                
                if len(icons_nearby) >= 3:
                    doc_row = parent
                    print(f"    ✅ Found Customer Creation row with {len(icons_nearby)} icons")
                    break
            
            if not doc_row:
                # Alternative: Find by class or structure
                try:
                    # Common patterns: docList, document-list, doc-item, etc.
                    doc_row = self.driver.find_element(By.XPATH,
                        "//*[contains(@class, 'docList') or contains(@class, 'document')]" +
                        "//*[contains(text(), 'Customer Creation')]/ancestor::*[1]"
                    )
                    print("    ✅ Found Customer Creation row by class")
                except:
                    pass
            
            if not doc_row:
                raise Exception("Could not find Customer Creation row with action icons")
            
            # Save document row HTML for debugging
            doc_row_html = doc_row.get_attribute("outerHTML")
            with open("document_row.html", "w", encoding="utf-8") as f:
                f.write(doc_row_html)
            
            print(f"    📋 Row HTML preview:\n{doc_row_html[:500]}\n")
            print("    💾 Saved row HTML to document_row.html")
            
            # STRATEGY: Find "Customer Creation" text, then look for icons in nearby rows
            
            # The row structure is likely: <div> with text "Customer Creation" and sibling <div>s with icons
            # OR: all icons are in the same container as the text
            
            data_row = doc_row  # Use the found row as data row
            
            # FIND EYE ICON - Multiple strategies
            eye_icon = None
            
            print(f"    🔍 Looking for eye icon in row...")
            
            # Get all clickable elements in the row
            all_clickables = data_row.find_elements(By.XPATH, 
                ".//i | .//img | .//svg | .//a[not(text())] | .//button[not(text())] | .//*[@onclick]"
            )
            print(f"    📊 Found {len(all_clickables)} clickable elements")
            
            # Method 1: Find by class name (most reliable)
            for elem in all_clickables:
                class_attr = elem.get_attribute("class") or ""
                if "eye" in class_attr.lower() or "view" in class_attr.lower():
                    eye_icon = elem
                    print(f"    👁️ Method 1: Found eye by class '{class_attr}'")
                    break
            
            # Method 2: Find by title or alt attribute
            if not eye_icon:
                for elem in all_clickables:
                    title = elem.get_attribute("title") or elem.get_attribute("alt") or ""
                    if "view" in title.lower() or "preview" in title.lower():
                        eye_icon = elem
                        print(f"    👁️ Method 2: Found by title '{title}'")
                        break
            
            # Method 3: Use position (based on your screenshot - 4th icon)
            if not eye_icon and len(all_clickables) >= 4:
                eye_icon = all_clickables[3]  # 4th element (0-indexed)
                print(f"    👁️ Method 3: Using 4th clickable element")
            
            # Method 4: First clickable element (last resort)
            if not eye_icon and all_clickables:
                eye_icon = all_clickables[0]
                print(f"    👁️ Method 4: Using first clickable element")
            
            if not eye_icon:
                raise Exception(f"Could not find eye icon (found {len(all_clickables)} clickables)")
            
            # Get clickable parent (icon might be inside <a> or <button>)
            try:
                clickable = eye_icon.find_element(By.XPATH, 
                    "./ancestor::a[1] | ./ancestor::button[1] | ./parent::*[@onclick]"
                )
                print("    ✅ Found clickable parent")
            except:
                clickable = eye_icon
                print("    ✅ Using icon directly")
            
            # CLICK EYE ICON
            self.driver.execute_script("arguments[0].scrollIntoView(true);", clickable)
            time.sleep(1)
            
            try:
                clickable.click()
            except:
                self.driver.execute_script("arguments[0].click();", clickable)
            
            print("    👁️ Clicked eye icon, waiting for PDF preview...")
            time.sleep(5)
            self.driver.save_screenshot("after_eye_click.png")
            
            # FIND DOWNLOAD BUTTON
            download_button = None
            
            # Method 1: Find download image
            try:
                download_imgs = self.driver.find_elements(By.XPATH,
                    "//img[contains(@src, 'download') or contains(@alt, 'download')] | " +
                    "//i[contains(@class, 'download')] | " +
                    "//button[contains(@class, 'download')]"
                )
                if download_imgs:
                    # Get parent <a> tag
                    try:
                        download_button = download_imgs[-1].find_element(By.XPATH, "./ancestor::a[1]")
                    except:
                        download_button = download_imgs[-1]
                    print(f"    ⬇️ Found download button")
            except:
                pass
            
            # Method 2: Find by href pattern
            if not download_button:
                try:
                    download_links = self.driver.find_elements(By.XPATH,
                        "//a[contains(@href, 'download') or @download] | " +
                        "//button[contains(@onclick, 'download')]"
                    )
                    if download_links:
                        download_button = download_links[-1]
                        print("    ⬇️ Found download link")
                except:
                    pass
            
            if not download_button:
                self.driver.save_screenshot("no_download_button.png")
                raise Exception("Could not find download button - check no_download_button.png")
            
            # Get existing PDFs before download
            import platform
            if platform.system() == "Windows":
                downloads_folder = os.path.join(os.environ["USERPROFILE"], "Downloads")
            else:
                downloads_folder = os.path.join(os.path.expanduser("~"), "Downloads")
            
            before_pdfs = set([f for f in os.listdir(downloads_folder) if f.endswith('.pdf')])
            
            # CLICK DOWNLOAD
            self.driver.execute_script("arguments[0].scrollIntoView(true);", download_button)
            time.sleep(1)
            
            try:
                download_button.click()
            except:
                self.driver.execute_script("arguments[0].click();", download_button)
            
            print("    ⬇️ Clicked download, waiting for file...")
            
            # Wait for download to complete
            downloaded_file = None
            for i in range(30):
                time.sleep(1)
                current_pdfs = set([f for f in os.listdir(downloads_folder) if f.endswith('.pdf')])
                new_pdfs = current_pdfs - before_pdfs
                
                if new_pdfs:
                    downloaded_file = os.path.join(downloads_folder, list(new_pdfs)[0])
                    print(f"    ✅ Downloaded: {list(new_pdfs)[0]}")
                    break
            
            if not downloaded_file:
                # Use most recent PDF
                all_pdfs = [f for f in os.listdir(downloads_folder) if f.endswith('.pdf')]
                if all_pdfs:
                    all_pdfs.sort(key=lambda f: os.path.getmtime(os.path.join(downloads_folder, f)), reverse=True)
                    downloaded_file = os.path.join(downloads_folder, all_pdfs[0])
                    print(f"    📄 Using most recent PDF: {all_pdfs[0]}")
                else:
                    raise Exception("No PDF found in Downloads")
            
            # Move to save folder
            filename = f"customer_creation_{int(time.time())}.pdf"
            filepath = os.path.join(save_folder, filename)
            
            import shutil
            shutil.move(downloaded_file, filepath)
            
            print(f"    ✅ Saved: {filename} ({os.path.getsize(filepath):,} bytes)")
            
            # Close modal
            try:
                from selenium.webdriver.common.keys import Keys
                from selenium.webdriver.common.action_chains import ActionChains
                ActionChains(self.driver).send_keys(Keys.ESCAPE).perform()
                time.sleep(2)
            except:
                pass
            
            return filepath
            
        except Exception as e:
            self.driver.save_screenshot("download_error.png")
            raise Exception(f"Download failed: {str(e)}")
    
    def logout(self):
        """Logout and close browser"""
        try:
            self.driver.quit()
            self.logged_in = False
            print("✅ Logged out")
        except:
            pass


def fetch_all_pending_pdfs(username, password, save_folder):
    """
    Main function to fetch all pending PDFs
    Returns list of downloaded PDF paths
    """
    scraper = ManchtechScraper(username, password)
    downloaded_pdfs = []
    
    try:
        # Login
        scraper.login()
        
        # Get pending transactions
        pending_txns = scraper.get_pending_transactions()
        
        if not pending_txns:
            print("ℹ️ No pending transactions found")
            return []
        
        # Download each PDF
        print(f"\n📥 Downloading {len(pending_txns)} PDF(s)...\n")
        for idx, txn in enumerate(pending_txns, 1):
            try:
                print(f"[{idx}/{len(pending_txns)}] Transaction: {txn['transaction_id']}")
                
                pdf_path = scraper.download_customer_creation_pdf(
                    txn['row_element'],
                    save_folder
                )
                downloaded_pdfs.append(pdf_path)
                time.sleep(3)
                
            except Exception as e:
                print(f"  ⚠️ Failed: {str(e)}")
                continue
        
        print(f"\n✅ Downloaded {len(downloaded_pdfs)} PDF(s)")
        return downloaded_pdfs
        
    except Exception as e:
        raise Exception(f"Scraping failed: {str(e)}")
    
    finally:
        scraper.logout()
        
        
        