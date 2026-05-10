import json
import time
from playwright.sync_api import sync_playwright
from combobox_handler import search_and_extract_all_combobox_data

def main():
    print("=" * 70)
    print(" DYNAMIC COURT & CASE CATEGORY SCRAPER (PLAYWRIGHT CDP) ")
    print("=" * 70)
    print("This script connects to your already open Edge browser, extracts all courts")
    print("by simulating typing and virtual scrolling, selects each court, and extracts")
    print("all of its corresponding case categories. The final output is saved as JSON.")
    print("=" * 70)
    
    port = 9222
    print(f"Connecting to Edge on port {port} via CDP...")
    
    with sync_playwright() as p:
        try:
            # Connect to already running Edge browser
            browser = p.chromium.connect_over_cdp(f"http://localhost:{port}")
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.new_page()
            
            print(f"Connected! Current Page URL: {page.url}")
            print("Starting extraction process...")
            
            # --------------------------------------------------------------------------
            # STEP 1: Extract all unique courts using our generic reusable function
            # --------------------------------------------------------------------------
            print("\nStep 1: Gathering all unique court locations using generic combobox extractor...")
            court_input_selector = 'app-searchable-dropdown-field[name="location"] input[role="combobox"], input[role="combobox"]'
            
            courts_list = search_and_extract_all_combobox_data(
                page=page,
                combobox_selector=court_input_selector,
                listbox_selector='[role="listbox"]',
                option_selector='[role="option"]'
            )
            
            print(f"\nSuccessfully gathered {len(courts_list)} unique courts!")
            print("First 10 courts:", courts_list[:10])
            
            # --------------------------------------------------------------------------
            # STEP 2: Loop through each court, select it, and extract Case Categories
            # --------------------------------------------------------------------------
            results_table = []
            court_input = page.locator(court_input_selector).first
            
            print("\nStep 2: Extracting Case Categories for each court...")
            for idx, court in enumerate(courts_list):
                print(f"[{idx + 1}/{len(courts_list)}] Processing Court: {court}")
                
                try:
                    # Click Court Combobox and search for exact court
                    court_input.click()
                    court_input.fill(court)
                    page.wait_for_timeout(1000)
                    
                    # Click matching option
                    option = page.locator('[role="option"]', has_text=court).first
                    if option.count() > 0:
                        option.click()
                        page.wait_for_timeout(1500)  # Wait for Angular to update UI
                    else:
                        print(f"  Warning: Option for '{court}' not found in dropdown.")
                        continue
                        
                    # Find Case Category Combobox (usually the second combobox input)
                    category_inputs = page.locator('input[role="combobox"]')
                    if category_inputs.count() < 2:
                        print("  Warning: Case Category combobox not found/enabled.")
                        continue
                        
                    category_input = category_inputs.nth(1)
                    category_input.click()
                    page.wait_for_timeout(1000)
                    
                    # Extract categories (handling virtual scrolling of categories dropdown if virtualized)
                    categories_set = set()
                    cat_listbox = page.locator('[role="listbox"]')
                    
                    if cat_listbox.count() > 0:
                        last_scroll_top = -1
                        scroll_attempts = 0
                        
                        while scroll_attempts < 10:
                            options = page.locator('[role="option"]')
                            for i in range(options.count()):
                                txt = options.nth(i).inner_text().strip()
                                # Prevent capturing court names if dropdown content is shared
                                if txt and txt not in courts_list:
                                    categories_set.add(txt)
                                    
                            current_scroll_top = page.evaluate(
                                "(sel) => { "
                                "  const el = document.querySelector(sel); "
                                "  if (el) { el.scrollTop += 300; return el.scrollTop; } "
                                "  return -1; "
                                "}",
                                '[role="listbox"]'
                            )
                            
                            if current_scroll_top == last_scroll_top or current_scroll_top == -1:
                                break
                                
                            last_scroll_top = current_scroll_top
                            scroll_attempts += 1
                            page.wait_for_timeout(300)
                            
                    categories_list = sorted(list(categories_set))
                    print(f"  Found {len(categories_list)} categories: {categories_list}")
                    
                    # Save structured data
                    results_table.append({
                        "Court Location": court,
                        "Case Category": categories_list
                    })
                    
                except Exception as e:
                    print(f"  Error processing court '{court}': {e}")
                    continue
                    
            # --------------------------------------------------------------------------
            # STEP 3: Save Output as JSON
            # --------------------------------------------------------------------------
            output_file = "courts_and_categories.json"
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(results_table, f, indent=2, ensure_ascii=False)
                
            print("\n" + "=" * 70)
            print(f"SUCCESS: Data fully extracted and saved to {output_file}!")
            print("=" * 70)
            
        except Exception as e:
            print(f"\nFailed to connect or execute scraper: {e}")
            print("Please ensure Edge is running with --remote-debugging-port=9222")

if __name__ == "__main__":
    main()
