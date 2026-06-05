#!/usr/bin/env python3
"""
Download Flood Data - Open NC FRIS website and select county
Opens fris.nc.gov/download in Chromium and selects the specified county
"""

import os
import sys
import json
import zipfile
import glob
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options

# NC County FIPS codes mapping
NC_COUNTY_FIPS = {
    'ALAMANCE': '001',
    'ALEXANDER': '003',
    'ALLEGHANY': '005',
    'ANSON': '007',
    'ASHE': '009',
    'AVERY': '011',
    'BEAUFORT': '013',
    'BERTIE': '015',
    'BLADEN': '017',
    'BRUNSWICK': '019',
    'BUNCOMBE': '021',
    'BURKE': '023',
    'CABARRUS': '025',
    'CALDWELL': '027',
    'CAMDEN': '029',
    'CARTERET': '031',
    'CASWELL': '033',
    'CATAWBA': '035',
    'CHATHAM': '037',
    'CHEROKEE': '039',
    'CHOWAN': '041',
    'CLAY': '043',
    'CLEVELAND': '045',
    'COLUMBUS': '047',
    'CRAVEN': '049',
    'CUMBERLAND': '051',
    'CURRITUCK': '053',
    'DARE': '055',
    'DAVIDSON': '057',
    'DAVIE': '059',
    'DUPLIN': '061',
    'DURHAM': '063',
    'EDGECOMBE': '065',
    'FORSYTH': '067',
    'FRANKLIN': '069',
    'GASTON': '071',
    'GATES': '073',
    'GRAHAM': '075',
    'GRANVILLE': '077',
    'GREENE': '079',
    'GUILFORD': '081',
    'HALIFAX': '083',
    'HARNETT': '085',
    'HAYWOOD': '087',
    'HENDERSON': '089',
    'HERTFORD': '091',
    'HOKE': '093',
    'HYDE': '095',
    'IREDELL': '097',
    'JACKSON': '099',
    'JOHNSTON': '101',
    'JONES': '103',
    'LEE': '105',
    'LENOIR': '107',
    'LINCOLN': '109',
    'MCDOWELL': '111',
    'MACON': '113',
    'MADISON': '115',
    'MARTIN': '117',
    'MECKLENBURG': '119',
    'MITCHELL': '121',
    'MONTGOMERY': '123',
    'MOORE': '125',
    'NASH': '127',
    'NEW HANOVER': '129',
    'NORTHAMPTON': '131',
    'ONSLOW': '133',
    'ORANGE': '135',
    'PAMLICO': '137',
    'PASQUOTANK': '139',
    'PENDER': '141',
    'PERQUIMANS': '143',
    'PERSON': '145',
    'PITT': '147',
    'POLK': '149',
    'RANDOLPH': '151',
    'RICHMOND': '153',
    'ROBESON': '155',
    'ROCKINGHAM': '157',
    'ROWAN': '159',
    'RUTHERFORD': '161',
    'SAMPSON': '163',
    'SCOTLAND': '165',
    'STANLY': '167',
    'STOKES': '169',
    'SURRY': '171',
    'SWAIN': '173',
    'TRANSYLVANIA': '175',
    'TYRRELL': '177',
    'UNION': '179',
    'VANCE': '181',
    'WAKE': '183',
    'WARREN': '185',
    'WASHINGTON': '187',
    'WATAUGA': '189',
    'WAYNE': '191',
    'WILKES': '193',
    'WILSON': '195',
    'YADKIN': '197',
    'YANCEY': '199',
    'EASTERN BAND CHEROKEE': '201'
}

def open_fris_and_select_county(county_name):
    """
    Open FRIS website in Chromium and select the specified county
    """
    driver = None
    try:
        print(f"📂 Processing flood data for {county_name}...", flush=True)

        # Setup folder structure
        county_folder_name = county_name.upper().replace(' ', '_')
        county_folder = os.path.join("/home/artie/Desktop", county_folder_name)

        if not os.path.exists(county_folder):
            os.makedirs(county_folder)

        # Create FEMA folder
        flood_folder = os.path.join(county_folder, "FEMA")
        if not os.path.exists(flood_folder):
            os.makedirs(flood_folder)

        print(f"📂 Created FEMA folder: {flood_folder}", flush=True)

        # Get FIPS code for county
        county_upper = county_name.upper().replace(' COUNTY', '').strip()
        fips_code = NC_COUNTY_FIPS.get(county_upper)

        # Check if file already exists in Downloads
        downloads_folder = os.path.expanduser("~/Downloads")
        county_name_formatted = county_upper.replace(' ', '').title()
        expected_filename = f"NCFlood_Effective_{county_name_formatted}_SHP.zip"
        expected_path = os.path.join(downloads_folder, expected_filename)

        latest_zip = None
        if os.path.exists(expected_path):
            print(f"✓ Found existing file in Downloads: {expected_filename}", flush=True)
            latest_zip = expected_path
        else:
            zip_files = glob.glob(os.path.join(downloads_folder, "*Effective*SHP.zip"))
            if zip_files:
                latest_zip = max(zip_files, key=os.path.getmtime)
                print(f"✓ Found existing file in Downloads: {os.path.basename(latest_zip)}", flush=True)

        # If file exists, skip browser download and go straight to extraction
        if latest_zip and os.path.exists(latest_zip):
            print(f"✓ Skipping browser download, using existing file", flush=True)
        else:
            print(f"🌐 Opening FRIS website for {county_name}...", flush=True)

        if not fips_code:
            return {
                "status": "error",
                "county": county_name,
                "error": f"County {county_name} not found in NC FIPS codes",
                "timestamp": datetime.now().isoformat()
            }

        # Define URL at top level
        url = "https://fris.nc.gov/download"

        # Only run browser if file doesn't exist in Downloads
        if not latest_zip:
            print(f"🔍 Found FIPS code: {fips_code}", flush=True)

            # Setup Selenium WebDriver
            print(f"🌐 Opening {url} in Chromium...", flush=True)
            chrome_options = Options()
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--window-size=1920,1080")

            driver = webdriver.Chrome(options=chrome_options)
            driver.set_window_size(1920, 1080)
            driver.get(url)

            # Wait for county dropdown to be present
            print(f"⏳ Waiting for page to load...", flush=True)
            wait = WebDriverWait(driver, 30)

            # Wait for the dropdown to be clickable
            county_dropdown = wait.until(
                EC.element_to_be_clickable((By.ID, "county"))
            )

            print(f"✓ Page loaded, dropdown ready", flush=True)

            # Wait for dropdown options to fully load
            print(f"⏳ Waiting 20 seconds for dropdown options to load...", flush=True)
            import time
            time.sleep(20)

            # Select the county by FIPS code value (e.g., "007" for Anson)
            print(f"🎯 Selecting {county_name} (FIPS: {fips_code})...", flush=True)
            select = Select(county_dropdown)
            select.select_by_value(fips_code)

            print(f"✅ County {county_name} selected", flush=True)

            # Wait for page to update after county selection
            import time
            time.sleep(5)

            # Click the Search button - look for button by finding parent div with Search text
            print(f"🔍 Clicking Search button...", flush=True)
            search_button = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//span[contains(text(), 'Search')]/.."))
            )
            search_button.click()
            print(f"✅ Search button clicked", flush=True)

            # Wait for results to load
            print(f"⏳ Waiting for download results...", flush=True)
            import time
            time.sleep(2)  # Give page time to load results

            # Wait for Effective Shapefiles section to appear
            # The HTML structure is: <label><b>Effective Shapefiles</b></label><a class="blue-link">Download</a>
            download_link = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//b[text()='Effective Shapefiles']/ancestor::label/following-sibling::a[@class='blue-link']"))
            )
            print(f"✓ Found Effective Shapefiles download link", flush=True)

            # Scroll to element and click
            print(f"📥 Clicking Effective Shapefiles download...", flush=True)
            driver.execute_script("arguments[0].scrollIntoView(true);", download_link)
            time.sleep(1)
            download_link.click()
            print(f"✅ Download started", flush=True)

            # Wait for download to complete
            print(f"⏳ Waiting 120 seconds for download to complete...", flush=True)
            time.sleep(120)
            print(f"✅ Download complete", flush=True)

            # Close the browser window
            print(f"🔒 Closing browser window...", flush=True)
            driver.quit()
            print(f"✅ Browser closed", flush=True)

            # After browser closes, find the downloaded file with retry logic
            print(f"🔍 Searching Downloads folder for FEMA file...", flush=True)
            import time as time_module
            for attempt in range(5):  # Try 5 times with 2 second delays
                if os.path.exists(expected_path):
                    latest_zip = expected_path
                    print(f"✓ Found file on attempt {attempt + 1}: {expected_filename}", flush=True)
                    break
                zip_files = glob.glob(os.path.join(downloads_folder, "*Effective*SHP.zip"))
                if zip_files:
                    latest_zip = max(zip_files, key=os.path.getmtime)
                    print(f"✓ Found file on attempt {attempt + 1}: {os.path.basename(latest_zip)}", flush=True)
                    break
                if attempt < 4:
                    time_module.sleep(2)

            if not latest_zip:
                print(f"⚠️ Warning: ZIP file not found in Downloads after download", flush=True)

        if latest_zip and os.path.exists(latest_zip):
            print(f"📦 Extracting {os.path.basename(latest_zip)} to {flood_folder}...", flush=True)
            try:
                with zipfile.ZipFile(latest_zip, 'r') as zip_ref:
                    zip_ref.extractall(flood_folder)
                    file_count = len(zip_ref.namelist())
                print(f"✅ Extracted {file_count} files to FEMA folder", flush=True)

                # Remove the zip file from Downloads
                try:
                    os.remove(latest_zip)
                    print(f"🗑️ Cleaned up: removed ZIP from Downloads", flush=True)
                except Exception as rm_e:
                    print(f"⚠️ Could not delete ZIP: {rm_e}", flush=True)
            except Exception as e:
                print(f"❌ Error extracting: {e}", flush=True)
                return {
                    "status": "error",
                    "county": county_name,
                    "error": f"Failed to extract FEMA data: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                }
        else:
            print(f"⚠️ No ZIP file found in Downloads - manual download may be required", flush=True)

        result = {
            "status": "success",
            "action": "opened_and_selected",
            "county": county_name,
            "fips_code": fips_code,
            "browser": "chromium",
            "url": url,
            "flood_folder": flood_folder,
            "instructions": f"Click 'Search' to download flood data for {county_name}, then place files in: {flood_folder}",
            "timestamp": datetime.now().isoformat(),
            "error": None
        }

        print(f"✅ FRIS website opened and county selected successfully", flush=True)
        return result

    except Exception as e:
        print(f"❌ Error: {str(e)}", flush=True)
        return {
            "status": "error",
            "county": county_name,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

if __name__ == "__main__":
    county_name = sys.argv[1] if len(sys.argv) > 1 else input("Enter county name: ")

    result = open_fris_and_select_county(county_name)

    # Save result JSON
    with open("/tmp/download_flood_data_result.json", 'w') as f:
        json.dump(result, f, indent=2)

    print(json.dumps(result, indent=2))

    sys.exit(0 if result["status"] == "success" else 1)
