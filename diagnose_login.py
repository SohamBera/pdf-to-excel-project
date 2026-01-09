"""
Diagnostic script to inspect manchtech.com login page structure
This will help us understand how to login correctly
"""

import requests
from bs4 import BeautifulSoup

def inspect_login_page():
    """Inspect the login page to find correct form structure"""
    
    print("=" * 60)
    print("INSPECTING MANCHTECH.COM LOGIN PAGE")
    print("=" * 60)
    
    # Try different possible login URLs
    possible_urls = [
        "https://manchtech.com/login",
        "https://manchtech.com/1stParty.html",
        "https://manchtech.com/auth/login",
        "https://manchtech.com/signin",
        "https://manchtech.com",
    ]
    
    session = requests.Session()
    
    for url in possible_urls:
        print(f"\n🔍 Trying URL: {url}")
        try:
            response = session.get(url, timeout=10)
            print(f"   Status Code: {response.status_code}")
            
            if response.status_code != 200:
                print(f"   ❌ Failed to load")
                continue
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find all forms on the page
            forms = soup.find_all('form')
            print(f"   Forms found: {len(forms)}")
            
            if len(forms) == 0:
                print("   ⚠️ No forms found - might need authentication or JavaScript")
                continue
            
            # Inspect each form
            for i, form in enumerate(forms, 1):
                print(f"\n   📋 FORM #{i}")
                print(f"      Action: {form.get('action', 'N/A')}")
                print(f"      Method: {form.get('method', 'GET').upper()}")
                
                # Find all input fields
                inputs = form.find_all('input')
                print(f"      Input fields ({len(inputs)}):")
                
                for inp in inputs:
                    field_name = inp.get('name', 'NO_NAME')
                    field_type = inp.get('type', 'text')
                    field_value = inp.get('value', '')
                    print(f"        - {field_name} (type={field_type}, value='{field_value}')")
                
                # Check if this looks like a login form
                input_names = [inp.get('name', '').lower() for inp in inputs]
                if any('user' in name or 'email' in name or 'login' in name for name in input_names):
                    if any('pass' in name for name in input_names):
                        print(f"      ✅ This looks like a LOGIN FORM!")
            
            # Save the HTML for manual inspection
            with open("login_page.html", "w", encoding="utf-8") as f:
                f.write(response.text)
            print(f"\n   💾 Full HTML saved to: login_page.html")
            
            # Check if page contains login-related text
            page_text = response.text.lower()
            keywords = ['login', 'signin', 'username', 'password', 'email']
            found_keywords = [kw for kw in keywords if kw in page_text]
            print(f"\n   🔑 Login keywords found: {', '.join(found_keywords)}")
            
            break  # Stop after first successful page load
            
        except Exception as e:
            print(f"   ❌ Error: {str(e)}")
            continue
    
    print("\n" + "=" * 60)
    print("INSPECTION COMPLETE")
    print("=" * 60)
    print("\n📝 Next steps:")
    print("1. Open 'login_page.html' in a browser to see the form")
    print("2. Look at the form field names above")
    print("3. Update web_scraper.py with correct field names")


if __name__ == "__main__":
    inspect_login_page()