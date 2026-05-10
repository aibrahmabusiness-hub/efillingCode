import time
from typing import Union

# ==============================================================================
# APPROACH 1: PLAYWRIGHT (RECOMMENDED & MODERN)
# ==============================================================================

def get_combobox_options_playwright(page, search_query: str = "a") -> str:
    """
    Retrieves options from a combobox dropdown using Playwright's native API.
    """
    input_selector = 'input[aria-describedby="caseCategory-instructions"], app-searchable-dropdown-field[name="caseCategory"] input, input[id*="caseCategory"], input[aria-describedby*="Category"]'
    input_element = page.locator(input_selector).first
    
    if input_element.count() == 0:
        return "ERROR: Category combobox not found"
        
    input_element.fill(search_query)
    
    page.evaluate(
        "(el) => { "
        "  el.dispatchEvent(new Event('input', { bubbles: true })); "
        "  el.dispatchEvent(new Event('change', { bubbles: true })); "
        "}",
        input_element.element_handle()
    )
    
    page.wait_for_timeout(3000)
    
    options_selector = '[role="option"]'
    options = page.locator(options_selector)
    
    if options.count() == 0:
        return "ERROR: No category dropdown values found"
        
    results = []
    for i in range(options.count()):
        text = options.nth(i).inner_text().strip()
        if text:
            results.append(text)
            
    return ", ".join(results)


# ==============================================================================
# APPROACH 4: GENBOBOX DATA EXTRACTION FUNCTION
# ==============================================================================

def search_and_extract_all_combobox_data(
    page, 
    combobox_selector: str, 
    listbox_selector: str = '[role="listbox"]', 
    option_selector: str = '[role="option"]',
    search_patterns = None
) -> list:
    """
    Generic function to search a combobox, programmatically scroll its lazy-loaded dropdown,
    and return all unique extracted options as a list.
    """
    input_element = page.locator(combobox_selector).first
    if input_element.count() == 0:
        print(f"ERROR: Combobox selector '{combobox_selector}' not found.")
        return []
        
    unique_options = set()
    
    if search_patterns is None:
        search_chars = list("abcdefghijklmnopqrstuvwxyz")
    elif isinstance(search_patterns, str):
        search_chars = [search_patterns]
    else:
        search_chars = list(search_patterns)
    
    for char in search_chars:
        input_element.click()
        input_element.fill(char)
        page.wait_for_timeout(1000)  # Wait for dropdown to populate
        
        listbox = page.locator(listbox_selector)
        if listbox.count() > 0:
            last_scroll_top = -1
            scroll_attempts = 0
            
            while scroll_attempts < 15:
                options = page.locator(option_selector)
                for i in range(options.count()):
                    txt = options.nth(i).inner_text().strip()
                    if txt:
                        unique_options.add(txt)
                        
                current_scroll_top = page.evaluate(
                    "(sel) => { "
                    "  const el = document.querySelector(sel); "
                    "  if (el) { el.scrollTop += 350; return el.scrollTop; } "
                    "  return -1; "
                    "}",
                    listbox_selector
                )
                
                if current_scroll_top == last_scroll_top or current_scroll_top == -1:
                    break
                    
                last_scroll_top = current_scroll_top
                scroll_attempts += 1
                page.wait_for_timeout(300)
                
    return sorted(list(unique_options))


def run_category_extraction_for_aa(search_query = "a") -> str:
    """
    Dedicated wrapper function to connect to Edge and extract all unique case categories.
    This function is designed to be called directly from Automation Anywhere (AA).
    """
    if isinstance(search_query, (list, tuple)) and len(search_query) >= 2:
        return run_category_match_agent_for_aa(search_query)
        
    if isinstance(search_query, (list, tuple)):
        search_query = search_query[0] if len(search_query) > 0 else "a"
        
    search_query = str(search_query).strip()
    
    if search_query.startswith("{") and "case_category" in search_query:
        import json
        try:
            parsed = json.loads(search_query)
            case_cat = parsed.get("case_category", "")
            if case_cat:
                first_word = case_cat.split()[0].strip()
                search_query = "".join(char for char in first_word if char.isalnum())
        except Exception:
            pass
    
    from playwright.sync_api import sync_playwright
    
    port = 9222
    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.new_page()
            
            category_input_selector = 'input[aria-describedby="caseCategory-instructions"], app-searchable-dropdown-field[name="caseCategory"] input, input[id*="caseCategory"], input[aria-describedby*="Category"]'
            categories = search_and_extract_all_combobox_data(
                page=page,
                combobox_selector=category_input_selector,
                search_patterns=search_query
            )
            
            if not categories:
                return "ERROR: No categories found or dropdown not accessible."
                
            return ", ".join(categories)
        except Exception as e:
            return f"CONNECTION ERROR: Make sure Edge is running with --remote-debugging-port={port}. Details: {e}"


# ==============================================================================
# APPROACH 5: DUAL-PROMPT GEMINI AI-RPA AGENT FOR AUTOMATION ANYWHERE
# ==============================================================================

def call_gemini_api(api_key: str, prompt: str, text_content: str) -> str:
    """
    Calls the Gemini API (using gemini-2.5-flash) via a lightweight, zero-dependency urllib call.
    """
    import urllib.request
    import json
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    headers = {
        "Content-Type": "application/json"
    }
    payload = {
        "contents": [{
            "parts": [{
                "text": f"{prompt}\n\nTEXT CONTENT:\n{text_content}"
            }]
        }]
    }
    
    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        with urllib.request.urlopen(req) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            text = res_data["candidates"][0]["content"]["parts"][0]["text"].strip()
            if text.startswith("```"):
                text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text.rsplit("\n", 1)[0]
            return text.strip().replace('"', '').replace("'", "")
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return ""


def run_category_match_agent_for_aa(args) -> str:
    """
    RPA AI-Agent designed to be called directly from Automation Anywhere (AA) with a list of arguments.
    It clicks the Case Category combobox, extracts all preloaded options without typing, 
    consults Gemini (acting as an expert e-filing lawyer) to match the best option, 
    and selects it automatically.
    
    Args:
        args: A list/tuple where:
              args[0] = Raw Data (JSON string containing case metadata)
              args[1] = Google Gemini API Key
    Returns:
        The exact category name selected.
    """
    if not isinstance(args, (list, tuple)) or len(args) < 2:
        return "ERROR: Expected a list/tuple of 2 arguments [raw_data, api_key]."
        
    raw_data = str(args[0]).strip()
    api_key = str(args[1]).strip()
    
    if not raw_data:
        return "ERROR: Raw data argument is empty."
    if not api_key:
        return "ERROR: Gemini API Key is empty."
        
    from playwright.sync_api import sync_playwright
    
    print("STEP 2: Launching Microsoft Edge directly and navigating to Case Information URL...")
    with sync_playwright() as p:
        try:
            context = p.chromium.launch_persistent_context(
                user_data_dir="C:\\temp\\edge-profile",
                headless=False,
                channel="msedge",
                no_viewport=True
            )
            page = context.pages[0] if context.pages else context.new_page()
            
            target_url = "https://efiletx.tylertech.cloud/OfsEfsp/ui/edit-envelope/28066fb9-d1d4-45a5-a0cd-72108bdec62b/case-information"
            print(f"-> Navigating to: {target_url}...")
            
            try:
                page.goto(target_url, timeout=45000)
            except Exception as e:
                print(f"Warning during initial page.goto: {e}")
                
            page.wait_for_timeout(3000)  # Wait for page elements to render fully
            print(f"-> Active tab being used: '{page.title()}'")
            
            category_input_selector = 'input[aria-describedby="caseCategory-instructions"], app-searchable-dropdown-field[name="caseCategory"] input, input[id*="caseCategory"], input[aria-describedby*="Category"]'
            category_input = page.locator(category_input_selector).first
            
            if category_input.count() == 0:
                return "ERROR: Case Category combobox not found."
                
            print("STEP 0: Scrolling Case Category combobox into center view...")
            try:
                category_input.scroll_into_view_if_needed()
                page.evaluate("(el) => { if (el) { el.scrollIntoView({ block: 'center', behavior: 'smooth' }); } }", category_input.element_handle())
                page.wait_for_timeout(800)
            except Exception:
                pass
                
            print("STEP 1: Clicking Case Category combobox to load categories...")
            try:
                category_input.focus()
                page.wait_for_timeout(300)
                
                # Legend RPA Hack: Click 15 pixels from the right edge of the box to hit the dropdown chevron/arrow icon
                box = category_input.bounding_box()
                if box:
                    category_input.click(position={"x": box["width"] - 15, "y": box["height"] / 2})
                    print("-> Clicked right-edge chevron icon successfully.")
                else:
                    category_input.click()
                page.wait_for_timeout(500)
            except Exception as e:
                print(f"Warning during initial click: {e}")
                try:
                    category_input.click()
                except Exception:
                    pass
            
            # Accessibility Backup: Press Down Arrow key to force list expansion
            print("-> Pressing Down Arrow to expand dropdown...")
            page.keyboard.press("ArrowDown")
            page.wait_for_timeout(1500)  # Wait for dropdown options to render completely
            
            # Extract all visible option elements from the dropdown
            options = page.locator('[role="option"]')
            unique_options = set()
            for i in range(options.count()):
                txt = options.nth(i).inner_text().strip()
                if txt:
                    unique_options.add(txt)
            
            categories_list = sorted(list(unique_options))
            print(f"-> Extracted categories from dropdown: {categories_list}")
            
            if not categories_list:
                return "ERROR: No categories found in dropdown after clicking."
                
            print("STEP 2: Asking Gemini (acting as an e-filing expert lawyer) to select the best match...")
            match_prompt = (
                f"You are an expert e-filing lawyer in Texas. Act as an e-filing expert lawyer and analyze "
                f"the provided case metadata. Based on this metadata, select the best fit case category name "
                f"from this list of actual categories from the website:\n"
                f"{categories_list}\n\n"
                f"Return ONLY the exact matched string from the list. Do not include any extra explanation, markdown, or text."
            )
            exact_category = call_gemini_api(api_key, match_prompt, raw_data)
            print(f"-> Gemini selected exact category match: '{exact_category}'")
            
            if not exact_category or exact_category not in categories_list:
                print("Warning: Gemini matched category not in the list. Attempting fallback match...")
                matching_cats = [c for c in categories_list if exact_category.lower() in c.lower() or c.lower() in exact_category.lower()]
                if matching_cats:
                    exact_category = matching_cats[0]
                else:
                    exact_category = categories_list[0]
                print(f"-> Fallback match chosen: '{exact_category}'")
                
            print(f"STEP 3: Selecting '{exact_category}' in the website dropdown...")
            category_input.focus()
            
            # Clear input completely using keyboard actions
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            page.wait_for_timeout(500)
            
            # Type sequentially to trigger Angular/React input/change detection perfectly
            category_input.press_sequentially(exact_category, delay=20)
            page.wait_for_timeout(1000)
            
            # Trigger dispatch events programmatically as a backup
            page.evaluate(
                "(el) => { "
                "  if (el) { "
                "    el.dispatchEvent(new Event('input', { bubbles: true })); "
                "    el.dispatchEvent(new Event('change', { bubbles: true })); "
                "  } "
                "}",
                category_input.element_handle()
            )
            page.wait_for_timeout(1500)
            
            # Locate all options and look for the exact matching option
            options = page.locator('[role="option"]')
            option_found = False
            
            for i in range(options.count()):
                opt_element = options.nth(i)
                opt_text = opt_element.inner_text().strip()
                if opt_text.lower() == exact_category.lower():
                    try:
                        opt_element.click(timeout=3000)
                    except Exception:
                        opt_element.evaluate("(el) => el.click()")
                    option_found = True
                    break
            
            if option_found:
                page.wait_for_timeout(1500)
                return exact_category
            else:
                # Fallback to has_text click
                option = page.locator('[role="option"]', has_text=exact_category).first
                if option.count() > 0:
                    try:
                        option.click(timeout=3000)
                    except Exception:
                        option.evaluate("(el) => el.click()")
                    page.wait_for_timeout(1500)
                    return exact_category
                else:
                    return f"ERROR: Could not find option '{exact_category}' inside the filtered dropdown."
                
        except Exception as e:
            return f"AGENT ERROR: Details: {e}"


# ==============================================================================
# APPROACH 6: EXTRACT WITHOUT TYPING (FAST & CLEAN CLICK-ONLY)
# ==============================================================================

def extract_categories_without_typing(port: int = 9222) -> str:
    """
    Clicks the Case Category combobox to open the dropdown and extracts all categories
    directly without typing any characters.
    
    Returns:
        Comma-separated string of sorted unique categories found.
    """
    from playwright.sync_api import sync_playwright
    
    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.new_page()
            
            category_input_selector = 'input[aria-describedby="caseCategory-instructions"], app-searchable-dropdown-field[name="caseCategory"] input, input[id*="caseCategory"], input[aria-describedby*="Category"]'
            category_input = page.locator(category_input_selector).first
            
            if category_input.count() == 0:
                return "ERROR: Case Category combobox not found."
                
            # Click the combobox to open the dropdown list immediately
            category_input.click()
            page.wait_for_timeout(1500)  # Wait for dropdown to display options
            
            # Extract all visible option elements
            options = page.locator('[role="option"]')
            unique_options = set()
            for i in range(options.count()):
                txt = options.nth(i).inner_text().strip()
                if txt:
                    unique_options.add(txt)
                    
            if not unique_options:
                return "ERROR: No categories found in dropdown after clicking."
                
            return ", ".join(sorted(list(unique_options)))
        except Exception as e:
            return f"ERROR: {e}"
