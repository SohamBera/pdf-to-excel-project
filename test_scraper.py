"""
Test script to debug the web scraper independently
Run this to test if login and scraping works before integrating with Flask
"""

import os
from web_scraper import ManchtechScraper
from credentials import MANCHTECH_USERNAME, MANCHTECH_PASSWORD

def test_login():
    """Test login functionality"""
    print("=" * 60)
    print("TEST 1: Login to manchtech.com")
    print("=" * 60)
    
    scraper = ManchtechScraper(MANCHTECH_USERNAME, MANCHTECH_PASSWORD)
    
    try:
        scraper.login()
        print("✅ Login test PASSED")
        return scraper
    except Exception as e:
        print(f"❌ Login test FAILED: {str(e)}")
        return None


def test_fetch_pending(scraper):
    """Test fetching pending transactions"""
    print("\n" + "=" * 60)
    print("TEST 2: Fetch Pending Transactions")
    print("=" * 60)
    
    if not scraper:
        print("⚠️ Skipping (login failed)")
        return None
    
    try:
        pending = scraper.get_pending_transactions()
        print(f"✅ Found {len(pending)} pending transactions")
        
        for txn in pending:
            print(f"\n  Transaction ID: {txn['transaction_id']}")
            print(f"  Customer ID: {txn['customer_id']}")
            print(f"  Detail URL: {txn['detail_url']}")
            print(f"  Status: {txn['status']}")
        
        return pending
    except Exception as e:
        print(f"❌ Fetch test FAILED: {str(e)}")
        return None


def test_download_pdf(scraper, transaction):
    """Test downloading a single PDF"""
    print("\n" + "=" * 60)
    print("TEST 3: Download PDF")
    print("=" * 60)
    
    if not scraper or not transaction:
        print("⚠️ Skipping (previous tests failed)")
        return
    
    try:
        save_folder = "test_downloads"
        os.makedirs(save_folder, exist_ok=True)
        
        pdf_path = scraper.download_customer_creation_pdf(
            transaction['detail_url'],
            save_folder
        )
        
        print(f"✅ Download test PASSED")
        print(f"   PDF saved to: {pdf_path}")
        print(f"   File size: {os.path.getsize(pdf_path)} bytes")
        
    except Exception as e:
        print(f"❌ Download test FAILED: {str(e)}")


def main():
    """Run all tests"""
    print("\n" + "🧪" * 30)
    print("MANCHTECH WEB SCRAPER TEST SUITE")
    print("🧪" * 30 + "\n")
    
    # Test 1: Login
    scraper = test_login()
    
    # Test 2: Fetch pending transactions
    pending = test_fetch_pending(scraper)
    
    # Test 3: Download one PDF (if available)
    if pending and len(pending) > 0:
        test_download_pdf(scraper, pending[0])
    
    # Cleanup
    if scraper:
        scraper.logout()
    
    print("\n" + "=" * 60)
    print("TEST SUITE COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    main()