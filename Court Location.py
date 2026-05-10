import time
from typing import Union

# ==============================================================================
# APPROACH 1: PLAYWRIGHT (RECOMMENDED & MODERN)
# ==============================================================================

def get_combobox_options_playwright(page, search_query: str = "a") -> str:
    """
    Retrieves options from a combobox dropdown using Playwright's native API.
    
    Args:
        page: Playwright Page object.
        search_query: The text to search inside the combobox. Defaults to "a".
    Returns:
        Comma-separated string of options or an error message.
    """
    # STEP 1: Find the combobox input
    input_selector = 'input[role="combobox"]'
    input_element = page.locator(input_selector)
    
    if input_element.count() == 0:
        return "ERROR: Combobox not found"
        
    # STEP 2: Focus and type search query
    # page.fill() automatically handles focus and dispatches input/change events
    input_element.fill(search_query)
    
    # Optional: explicitly trigger dispatch events if needed
    page.evaluate(
        "(el) => { "
        "  el.dispatchEvent(new Event('input', { bubbles: true })); "
        "  el.dispatchEvent(new Event('change', { bubbles: true })); "
        "}",
        input_element.element_handle()
    )
    
    # STEP 3: Wait for dropdown to populate (3000ms)
    page.wait_for_timeout(3000)
    
    # STEP 4: Capture all dropdown options
    options_selector = '[role="option"]'
    options = page.locator(options_selector)
    
    if options.count() == 0:
        return "ERROR: No dropdown values found"
        
    results = []
    for i in range(options.count()):
        text = options.nth(i).inner_text().strip()
        if text:
            results.append(text)
            
    # STEP 5: Return comma-separated string
    return ", ".join(results)


def get_combobox_options_via_js_playwright(page) -> str:
    """
    Executes the exact original JavaScript code inside Playwright.
    
    Args:
        page: Playwright Page object.
    Returns:
        Comma-separated string of options or an error message.
    """
    js_code = """
    () => {
        // STEP 1: Find the combobox input
        var input = document.querySelector('input[role="combobox"]');

        if (!input) {
            return "ERROR: Combobox not found";
        }

        // STEP 2: Focus and type "a"
        input.focus();
        input.value = "a";

        // Trigger Angular/React change detection
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.dispatchEvent(new Event('change', { bubbles: true }));

        // STEP 3: Wait for dropdown to populate (important)
        var wait = ms => new Promise(resolve => setTimeout(resolve, ms));

        return wait(3000).then(() => {

            // STEP 4: Capture all dropdown options
            var options = document.querySelectorAll('[role="option"]');

            if (!options || options.length === 0) {
                return "ERROR: No dropdown values found";
            }

            var results = [];

            options.forEach(el => {
                var text = el.innerText.trim();
                if (text.length > 0) {
                    results.push(text);
                }
            });

            // STEP 5: Return comma-separated string
            return results.join(", ");
        });
    }
    """
    return page.evaluate(js_code)


# ==============================================================================
# APPROACH 2: SELENIUM (ENTERPRISE STANDARD)
# ==============================================================================

def get_combobox_options_selenium(driver) -> str:
    """
    Retrieves options from a combobox dropdown using Selenium's native API.
    
    Args:
        driver: Selenium WebDriver object.
    Returns:
        Comma-separated string of options or an error message.
    """
    from selenium.webdriver.common.by import By
    
    # STEP 1: Find the combobox input
    try:
        input_element = driver.find_element(By.CSS_SELECTOR, 'input[role="combobox"]')
    except Exception:
        return "ERROR: Combobox not found"
        
    # STEP 2: Focus and type "a"
    input_element.click()
    input_element.clear()
    input_element.send_keys("a")
    
    # Trigger Angular/React change detection
    driver.execute_script(
        "arguments[0].dispatchEvent(new Event('input', { bubbles: true }));"
        "arguments[0].dispatchEvent(new Event('change', { bubbles: true }));",
        input_element
    )
    
    # STEP 3: Wait for dropdown to populate (3000ms)
    time.sleep(3)
    
    # STEP 4: Capture all dropdown options
    options = driver.find_elements(By.CSS_SELECTOR, '[role="option"]')
    if not options:
        return "ERROR: No dropdown values found"
        
    results = []
    for el in options:
        text = el.text.strip()
        if text:
            results.append(text)
            
    # STEP 5: Return comma-separated string
    return ", ".join(results)


def get_combobox_options_via_js_selenium(driver) -> str:
    """
    Executes the original JavaScript code asynchronously using Selenium.
    
    Args:
        driver: Selenium WebDriver object.
    Returns:
        Comma-separated string of options or an error message.
    """
    # We use execute_async_script because of the Promise / setTimeout wait
    js_code = """
    var callback = arguments[arguments.length - 1];
    
    // STEP 1: Find the combobox input
    var input = document.querySelector('input[role="combobox"]');

    if (!input) {
        callback("ERROR: Combobox not found");
        return;
    }

    // STEP 2: Focus and type "a"
    input.focus();
    input.value = "a";

    // Trigger Angular/React change detection
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));

    // STEP 3: Wait for dropdown to populate (important)
    setTimeout(() => {

        // STEP 4: Capture all dropdown options
        var options = document.querySelectorAll('[role="option"]');

        if (!options || options.length === 0) {
            callback("ERROR: No dropdown values found");
            return;
        }

        var results = [];

        options.forEach(el => {
            var text = el.innerText.trim();
            if (text.length > 0) {
                results.push(text);
            }
        });

        // STEP 5: Return comma-separated string
        callback(results.join(", "));
    }, 3000);
    """
    return driver.execute_async_script(js_code)


# ==============================================================================
# APPROACH 3: CONNECTING TO ALREADY OPEN EDGE (PORT 9222)
# ==============================================================================

def run_on_existing_edge_playwright(search_query = "a", port: int = 9222) -> str:
    """
    Connects to an already open Edge instance via CDP and executes the logic.
    
    Before running this, start Edge from cmd/terminal with debugging enabled:
    msedge.exe --remote-debugging-port=9222 --user-data-dir="C:\\temp\\edge-profile"
    """
    # RPA Safeguard: If AA passes the argument as a list or tuple, unpack it
    if isinstance(search_query, (list, tuple)):
        search_query = search_query[0] if len(search_query) > 0 else "a"
        
    search_query = str(search_query).strip()
    
    from playwright.sync_api import sync_playwright
    
    print(f"Connecting to Edge on port {port} via CDP...")
    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
            # Use the active open tab, or open a new one if none exist
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.new_page()
            
            print(f"Connected! Executing combobox handler on active tab: {page.url}")
            result = get_combobox_options_playwright(page, search_query=search_query)
            return result
        except Exception as e:
            return f"CONNECTION ERROR: Make sure Edge is running with --remote-debugging-port={port}. Details: {e}"


def run_on_existing_edge_selenium(port: int = 9222) -> str:
    """
    Connects to an already open Edge instance via Selenium and executes the logic.
    
    Before running this, start Edge from cmd/terminal with debugging enabled:
    msedge.exe --remote-debugging-port=9222 --user-data-dir="C:\\temp\\edge-profile"
    """
    from selenium import webdriver
    from selenium.webdriver.edge.options import Options
    
    print(f"Connecting to Edge on port {port} via Selenium...")
    try:
        options = Options()
        options.add_experimental_option("debuggerAddress", f"127.0.0.1:{port}")
        
        # Connect using the Edge WebDriver
        driver = webdriver.Edge(options=options)
        
        print(f"Connected! Executing combobox handler on active tab: {driver.current_url}")
        result = get_combobox_options_selenium(driver)
        return result
    except Exception as e:
        return f"CONNECTION ERROR: Make sure Edge is running with --remote-debugging-port={port}. Details: {e}"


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
    
    Args:
        page: Playwright Page object.
        combobox_selector: CSS selector for the combobox input element.
        listbox_selector: CSS selector for the dropdown listbox container.
        option_selector: CSS selector for each option element inside the dropdown.
        search_patterns: A single string query or a list of queries to search. If None, defaults to a-z.
    Returns:
        Sorted list of unique options found.
    """
    input_element = page.locator(combobox_selector).first
    if input_element.count() == 0:
        print(f"ERROR: Combobox selector '{combobox_selector}' not found.")
        return []
        
    unique_options = set()
    
    # Resolve search patterns (defaults to a-z if none provided)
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
                # Capture all visible elements
                options = page.locator(option_selector)
                for i in range(options.count()):
                    txt = options.nth(i).inner_text().strip()
                    if txt:
                        unique_options.add(txt)
                        
                # Programmatically scroll the dropdown listbox to trigger lazy-rendering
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


def run_court_extraction_for_aa(search_query = "a") -> str:
    """
    Dedicated wrapper function to connect to Edge and extract all unique courts.
    This function is designed to be called directly from Automation Anywhere (AA).
    
    Args:
        search_query: The custom string/character to search the combobox for. Defaults to "a".
    Returns:
        Comma-separated string of unique court locations found.
    """
    # RPA Safeguard: If AA passes both raw_data and api_key as a list/tuple, redirect to the AI-Agent matcher!
    if isinstance(search_query, (list, tuple)) and len(search_query) >= 2:
        return run_court_match_agent_for_aa(search_query)
        
    if isinstance(search_query, (list, tuple)):
        search_query = search_query[0] if len(search_query) > 0 else "a"
        
    search_query = str(search_query).strip()
    
    # RPA Safeguard: If the search query is a JSON string, parse and extract the first word of exact_court_name
    if search_query.startswith("{") and "exact_court_name" in search_query:
        import json
        try:
            parsed = json.loads(search_query)
            exact_court = parsed.get("exact_court_name", "")
            if exact_court:
                first_word = exact_court.split()[0].strip()
                search_query = "".join(char for char in first_word if char.isalnum())
        except Exception:
            pass
    
    from playwright.sync_api import sync_playwright
    
    port = 9222
    with sync_playwright() as p:
        try:
            # Connect to already running Edge browser
            browser = p.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.new_page()
            
            # Extract courts using our generic helper with custom search query
            court_input_selector = 'app-searchable-dropdown-field[name="location"] input[role="combobox"], input[role="combobox"]'
            courts = search_and_extract_all_combobox_data(
                page=page,
                combobox_selector=court_input_selector,
                search_patterns=search_query
            )
            
            if not courts:
                return "ERROR: No courts found or dropdown not accessible."
                
            return ", ".join(courts)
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
            # Remove any unwanted markdown wrapping (like ```text)
            if text.startswith("```"):
                text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text.rsplit("\n", 1)[0]
            return text.strip().replace('"', '').replace("'", "")
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return ""


def run_court_match_agent_for_aa(args) -> str:
    """
    RPA AI-Agent designed to be called directly from Automation Anywhere (AA) with a list of arguments.
    
    Args:
        args: A list/tuple where:
              args[0] = Raw Data (unstructured legal text, email, or document content)
              args[1] = Google Gemini API Key
    Returns:
        String confirming the matched and selected court, or an error message.
    """
    # RPA Safeguard: Unpack the AA list of arguments
    if not isinstance(args, (list, tuple)) or len(args) < 2:
        return "ERROR: Expected a list/tuple of 2 arguments [raw_data, api_key]."
        
    raw_data = str(args[0]).strip()
    api_key = str(args[1]).strip()
    
    if not raw_data:
        return "ERROR: Raw data argument is empty."
    if not api_key:
        return "ERROR: Gemini API Key is empty."
        
    import json
    
    # STEP 1: Parse JSON raw data to get exact_court_name and its first word
    district_name = ""
    exact_court_from_json = ""
    
    try:
        parsed_json = json.loads(raw_data)
        exact_court_from_json = parsed_json.get("exact_court_name", "")
        if exact_court_from_json:
            # Extract first word, filtering out any trailing punctuation
            first_word = exact_court_from_json.split()[0].strip()
            district_name = "".join(char for char in first_word if char.isalnum())
            print(f"-> Parsed JSON! exact_court_name: '{exact_court_from_json}', First Word to search: '{district_name}'")
    except Exception as e:
        print(f"Warning: Raw data is not valid JSON, attempting Gemini extraction fallback... Error: {e}")

    if not district_name:
        print("Fallback: Asking Gemini to extract District/County name from raw data...")
        district_prompt = (
            "You are an expert legal assistant. Analyze the text content and find the county "
            "or district name (e.g. 'Harris', 'Travis', 'Dallas'). Return ONLY the county "
            "or district name. Do not include any other words, punctuation, or markdown formatting."
        )
        district_name = call_gemini_api(api_key, district_prompt, raw_data)
        print(f"-> Extracted District/County Name: '{district_name}'")
        
    if not district_name:
        return "ERROR: Could not extract district/county name from the raw data."
        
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
            
            # Use our generic dropdown extractor to search for the extracted district name
            court_input_selector = 'app-searchable-dropdown-field[name="location"] input[role="combobox"], input[role="combobox"]'
            court_input_el = page.locator(court_input_selector).first
            
            print("STEP 1.5: Scrolling Court Location combobox into center view...")
            try:
                court_input_el.scroll_into_view_if_needed()
                page.evaluate("(el) => { if (el) { el.scrollIntoView({ block: 'center', behavior: 'smooth' }); } }", court_input_el.element_handle())
                page.wait_for_timeout(800)
            except Exception:
                pass
                
            courts = search_and_extract_all_combobox_data(
                page=page,
                combobox_selector=court_input_selector,
                search_patterns=district_name
            )
            
            print(f"-> Found {len(courts)} matching court options from the dropdown: {courts}")
            if not courts:
                return f"ERROR: No matching court options found in the dropdown for '{district_name}'."
                
            print("STEP 3: Asking Gemini to select the exact matching court location from the dropdown options...")
            match_prompt = (
                f"You are an expert e-filing lawyer in Texas. Act as an e-filing expert lawyer and analyze "
                f"the provided case metadata. Based on this metadata, select the best fit court name "
                f"from this list of actual court locations from the website:\n"
                f"{courts}\n\n"
                f"Return ONLY the exact matched string from the list. Do not include any extra explanation, markdown, or text."
            )
            exact_court = call_gemini_api(api_key, match_prompt, raw_data)
            print(f"-> Gemini selected exact court match: '{exact_court}'")
            
            if not exact_court or exact_court not in courts:
                # If Gemini returned something close but not exact, find the best fuzzy string match from our list
                print("Warning: Gemini matched court not in the list. Attempting fallback match...")
                matching_courts = [c for c in courts if exact_court.lower() in c.lower() or c.lower() in exact_court.lower()]
                if matching_courts:
                    exact_court = matching_courts[0]
                else:
                    exact_court = courts[0]  # Fallback to the first found option
                print(f"-> Fallback match chosen: '{exact_court}'")
                
            print(f"STEP 4: Selecting '{exact_court}' in the website dropdown...")
            court_input = page.locator(court_input_selector).first
            court_input.focus()
            
            # Clear input completely using keyboard actions
            page.keyboard.press("Control+A")
            page.keyboard.press("Backspace")
            page.wait_for_timeout(500)
            
            # Type sequentially to trigger Angular/React input/change detection perfectly
            court_input.press_sequentially(exact_court, delay=20)
            page.wait_for_timeout(1000)
            
            # Trigger dispatch events programmatically as a backup
            page.evaluate(
                "(el) => { "
                "  if (el) { "
                "    el.dispatchEvent(new Event('input', { bubbles: true })); "
                "    el.dispatchEvent(new Event('change', { bubbles: true })); "
                "  } "
                "}",
                court_input.element_handle()
            )
            page.wait_for_timeout(1500)  # Wait for dropdown to filter and display
            
            # Locate all options and look for the exact matching option
            options = page.locator('[role="option"]')
            option_found = False
            
            for i in range(options.count()):
                opt_element = options.nth(i)
                opt_text = opt_element.inner_text().strip()
                if opt_text.lower() == exact_court.lower():
                    try:
                        opt_element.click(timeout=3000)
                    except Exception:
                        opt_element.evaluate("(el) => el.click()")
                    option_found = True
                    break
            
            if option_found:
                page.wait_for_timeout(1500)  # Wait for Angular/React to register the change
                return exact_court
            else:
                # Fallback to has_text click
                option = page.locator('[role="option"]', has_text=exact_court).first
                if option.count() > 0:
                    try:
                        option.click(timeout=3000)
                    except Exception:
                        option.evaluate("(el) => el.click()")
                    page.wait_for_timeout(1500)
                    return exact_court
                else:
                    return f"ERROR: Could not find option '{exact_court}' inside the filtered dropdown."
                
        except Exception as e:
            return f"AGENT ERROR: Details: {e}"
