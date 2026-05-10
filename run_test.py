import os
import sys
from combobox_handler import (
    run_on_existing_edge_playwright,
    run_on_existing_edge_selenium,
    get_combobox_options_playwright,
    get_combobox_options_via_js_playwright
)

def run_local_mock_test():
    from playwright.sync_api import sync_playwright
    print("\n--- RUNNING LOCAL MOCK PAGE TEST ---")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            
            html_path = os.path.abspath("mock_combobox.html")
            url = f"file:///{html_path.replace(os.sep, '/')}"
            print(f"Loading local page: {url}")
            page.goto(url)
            
            print("\nMethod 1: Native Playwright")
            print("Output:", get_combobox_options_playwright(page))
            
            page.reload()
            
            print("\nMethod 2: JS Evaluation")
            print("Output:", get_combobox_options_via_js_playwright(page))
            
            browser.close()
    except Exception as e:
        print(f"Local mock test failed: {e}")

def run_attached_test(framework="playwright"):
    print(f"\n--- ATTACHING TO ALREADY OPEN EDGE WINDOW ({framework.upper()}) ---")
    print("Ensure you launched Edge using:")
    print("  msedge.exe --remote-debugging-port=9222 --user-data-dir=\"C:\\temp\\edge-profile\"")
    print("-" * 60)
    
    if framework == "playwright":
        result = run_on_existing_edge_playwright()
    else:
        result = run_on_existing_edge_selenium()
        
    print("\nOutput from your open Edge window:")
    print(result)

def main():
    print("=" * 60)
    print(" COMBOBOX AUTOMATION RUNNER ")
    print("=" * 60)
    print("1. Run test on a mock local page (uses a headless browser)")
    print("2. Attach to your already open Edge window (via Playwright CDP)")
    print("3. Attach to your already open Edge window (via Selenium CDP)")
    print("=" * 60)
    
    # Check if a command line arg was passed, otherwise default to option 2 (since Edge is already open)
    choice = "2"
    if len(sys.argv) > 1:
        choice = sys.argv[1]
    else:
        try:
            val = input("Select option [Default: 2]: ").strip()
            if val:
                choice = val
        except (KeyboardInterrupt, EOFError):
            pass

    if choice == "1":
        run_local_mock_test()
    elif choice == "2":
        run_attached_test("playwright")
    elif choice == "3":
        run_attached_test("selenium")
    else:
        print("Invalid choice.")

if __name__ == "__main__":
    main()
