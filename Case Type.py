import time
from typing import Union

# ==============================================================================
# APPROACH 1: PLAYWRIGHT (RECOMMENDED & MODERN)
# ==============================================================================

def get_combobox_options_playwright(page, search_query: str = "a") -> str:
    """
    Retrieves options from a combobox dropdown using Playwright's native API.
    """
    input_selector = 'input[aria-describedby="caseType-instructions"], app-searchable-dropdown-field[name="caseType"] input, input[id*="caseType"], input[aria-describedby*="Type"]'
    input_element = page.locator(input_selector).first
    
    if input_element.count() == 0:
        return "ERROR: Case Type combobox not found"
        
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
        return "ERROR: No case type dropdown values found"
        
    results = []
    for i in range(options.count()):
        text = options.nth(i).inner_text().strip()
        if text:
            results.append(text)
            
    return ", ".join(results)


# ==============================================================================
# APPROACH 4: GENERIC COMBOBOX DATA EXTRACTION FUNCTION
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


def run_case_type_extraction_for_aa(search_query = "a") -> str:
    """
    Dedicated wrapper function to connect to Edge and extract all unique case types.
    This function is designed to be called directly from Automation Anywhere (AA).
    """
    if isinstance(search_query, (list, tuple)) and len(search_query) >= 2:
        return run_case_type_match_agent_for_aa(search_query)
        
    if isinstance(search_query, (list, tuple)):
        search_query = search_query[0] if len(search_query) > 0 else "a"
        
    search_query = str(search_query).strip()
    
    if search_query.startswith("{") and "case_type" in search_query:
        import json
        try:
            parsed = json.loads(search_query)
            case_type_val = parsed.get("case_type", "")
            if case_type_val:
                first_word = case_type_val.split()[0].strip()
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
            
            type_input_selector = 'input[aria-describedby="caseType-instructions"], app-searchable-dropdown-field[name="caseType"] input, input[id*="caseType"], input[aria-describedby*="Type"]'
            case_types = search_and_extract_all_combobox_data(
                page=page,
                combobox_selector=type_input_selector,
                search_patterns=search_query
            )
            
            if not case_types:
                return "ERROR: No case types found or dropdown not accessible."
                
            return ", ".join(case_types)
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


def run_case_type_match_agent_for_aa(args) -> str:
    """
    RPA AI-Agent designed to be called directly from Automation Anywhere (AA) with a list of arguments.
    It clicks the Case Type combobox, extracts all preloaded options without typing, 
    consults Gemini (acting as an expert e-filing lawyer) to match the best option, 
    and selects it automatically.
    
    Args:
        args: A list/tuple where:
              args[0] = Raw Data (JSON string containing case metadata)
              args[1] = Google Gemini API Key
    Returns:
        The exact case type name selected.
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
            
            type_input_selector = 'input[aria-describedby="caseType-instructions"], app-searchable-dropdown-field[name="caseType"] input, input[id*="caseType"], input[aria-describedby*="Type"]'
            type_input = page.locator(type_input_selector).first
            
            if type_input.count() == 0:
                return "ERROR: Case Type combobox not found."
                
            print("STEP 0: Scrolling Case Type combobox into center view...")
            try:
                type_input.scroll_into_view_if_needed()
                page.evaluate("(el) => { if (el) { el.scrollIntoView({ block: 'center', behavior: 'smooth' }); } }", type_input.element_handle())
                page.wait_for_timeout(800)
            except Exception:
                pass
                
            print("STEP 1: Clicking Case Type combobox to load case types...")
            try:
                type_input.focus()
                page.wait_for_timeout(300)
                
                # Legend RPA Hack: Click 15 pixels from the right edge of the box to hit the dropdown chevron/arrow icon
                box = type_input.bounding_box()
                if box:
                    type_input.click(position={"x": box["width"] - 15, "y": box["height"] / 2})
                    print("-> Clicked right-edge chevron icon successfully.")
                else:
                    type_input.click()
                page.wait_for_timeout(500)
            except Exception as e:
                print(f"Warning during initial click: {e}")
                try:
                    type_input.click()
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
            
            types_list = sorted(list(unique_options))
            print(f"-> Extracted case types from dropdown: {types_list}")
            
            if not types_list:
                return "ERROR: No case types found in dropdown after clicking."
                
            print("STEP 2: Asking Gemini (acting as an e-filing expert lawyer) to select the best match...")
            match_prompt = (
                f"You are an expert e-filing lawyer in Texas. Act as an e-filing expert lawyer and analyze "
                f"the provided case metadata. Based on this metadata, select the best fit case type name "
                f"from this list of actual case types from the website:\n"
                f"{types_list}\n\n"
                f"Return ONLY the exact matched string from the list. Do not include any extra explanation, markdown, or text."
            )
            exact_type = call_gemini_api(api_key, match_prompt, raw_data)
            print(f"-> Gemini selected exact case type match: '{exact_type}'")
            
            if not exact_type or exact_type not in types_list:
                print("Warning: Gemini matched case type not in the list. Attempting fallback match...")
                matching_types = [t for t in types_list if exact_type.lower() in t.lower() or t.lower() in exact_type.lower()]
                if matching_types:
                    exact_type = matching_types[0]
                else:
                    exact_type = types_list[0]
                print(f"-> Fallback match chosen: '{exact_type}'")
                
            print(f"STEP 3: Selecting '{exact_type}' in the website dropdown...")
            type_input.focus()
            
            # Clear input completely using keyboard actions
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            page.wait_for_timeout(500)
            
            # Type sequentially to trigger Angular/React input/change detection perfectly
            type_input.press_sequentially(exact_type, delay=20)
            page.wait_for_timeout(1000)
            
            # Trigger dispatch events programmatically as a backup
            page.evaluate(
                "(el) => { "
                "  if (el) { "
                "    el.dispatchEvent(new Event('input', { bubbles: true })); "
                "    el.dispatchEvent(new Event('change', { bubbles: true })); "
                "  } "
                "}",
                type_input.element_handle()
            )
            page.wait_for_timeout(1500)
            
            # Locate all options and look for the exact matching option
            options = page.locator('[role="option"]')
            option_found = False
            
            for i in range(options.count()):
                opt_element = options.nth(i)
                opt_text = opt_element.inner_text().strip()
                if opt_text.lower() == exact_type.lower():
                    try:
                        opt_element.click(timeout=3000)
                    except Exception:
                        opt_element.evaluate("(el) => el.click()")
                    option_found = True
                    break
            
            if option_found:
                page.wait_for_timeout(1500)
                return exact_type
            else:
                # Fallback to has_text click
                option = page.locator('[role="option"]', has_text=exact_type).first
                if option.count() > 0:
                    try:
                        option.click(timeout=3000)
                    except Exception:
                        option.evaluate("(el) => el.click()")
                    page.wait_for_timeout(1500)
                    return exact_type
                else:
                    return f"ERROR: Could not find option '{exact_type}' inside the filtered dropdown."
                
        except Exception as e:
            return f"AGENT ERROR: Details: {e}"
