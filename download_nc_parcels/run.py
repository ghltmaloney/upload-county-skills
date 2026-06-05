#!/usr/bin/env python3
"""
Download NC Parcels - Automated download of parcel shapefiles from NC OneMap
"""

import os
import json
import sys
import zipfile
import time
import shutil
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def download_nc_parcels(county_name):
    """
    Guide user to download parcels from NC OneMap and extract to County Shapefiles folder

    Args:
        county_name (str): NC county name (e.g., "ALAMANCE COUNTY")

    Returns:
        dict: Result JSON with status, folder path, instructions
    """
    try:
        # Normalize county name for folder
        county_folder_name = county_name.upper().replace(' ', '_')
        county_folder = os.path.join("/home/artie/Desktop", county_folder_name)
        shapefile_folder = os.path.join(county_folder, "County Shapefiles")
        county_value = county_name.split()[0].lower()  # e.g., "dare" for "DARE COUNTY"

        # Create county folder if it doesn't exist
        os.makedirs(county_folder, exist_ok=True)
        os.makedirs(shapefile_folder, exist_ok=True)

        # Check if correct county's ZIP already exists in Downloads before opening browser
        downloads_folder = os.path.expanduser("~/Downloads")
        existing_zip = None
        if os.path.exists(downloads_folder):
            for f in os.listdir(downloads_folder):
                if f.endswith('.zip') and county_value in f.lower():
                    existing_zip = os.path.join(downloads_folder, f)
                    print(f"✓ Found existing {county_name} ZIP in Downloads: {f}", flush=True)
                    break

        # If correct county ZIP exists, skip browser automation
        if existing_zip:
            print(f"📁 Using existing ZIP file...", flush=True)
            zip_path = os.path.join(county_folder, os.path.basename(existing_zip))
            shutil.move(existing_zip, zip_path)
            print(f"✓ ZIP moved to: {zip_path}", flush=True)
        else:
            # Open Chromium to NC OneMap with Selenium
            print(f"🌐 Opening Chromium (full-size) to nconemap.gov...", flush=True)
            try:
                options = webdriver.ChromeOptions()
                options.add_argument('--no-sandbox')
                options.add_argument('--start-maximized')
                options.add_argument('--disable-gpu')
                options.add_argument('--disable-dev-shm-usage')

                driver = webdriver.Chrome(options=options)
                driver.get('https://www.nconemap.gov/')

                # Wait for page to load
                print(f"⏳ Waiting for page to load (10 seconds)...", flush=True)
                time.sleep(10)

                # Scroll down to 1/4 of the page to find the iframe
                print(f"📜 Scrolling down (1/4 of page) to find download form...", flush=True)
                driver.execute_script("window.scrollBy(0, document.body.scrollHeight / 4);")
                time.sleep(3)  # Wait for content to settle after scroll

                wait = WebDriverWait(driver, 60)

                # Find and switch to the iframe containing the download form
                print(f"🔍 Finding download form iframe...", flush=True)
                try:
                    iframe = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'iframe[src*="file-downloads"]')))
                    print(f"✓ Found iframe", flush=True)
                except Exception as e:
                    # If wait fails, try direct find_elements
                    print(f"⚠️ WebDriver wait error, trying direct find...", flush=True)
                    iframes = driver.find_elements(By.TAG_NAME, 'iframe')
                    iframe = None
                    for frm in iframes:
                        src = frm.get_attribute('src')
                        if src and 'file-downloads' in src:
                            iframe = frm
                            print(f"✓ Found iframe directly", flush=True)
                            break
                    if not iframe:
                        raise Exception("Could not find file-downloads iframe")

                driver.switch_to.frame(iframe)
                print(f"✓ Switched to form iframe", flush=True)

                # Find the data_type select element inside the iframe
                print(f"🔍 Finding Parcels dropdown...", flush=True)
                select_element = wait.until(EC.element_to_be_clickable((By.ID, 'data_type')))
                print(f"✓ Found dropdown", flush=True)

                # Click the dropdown to open it
                print(f"🖱️ Clicking dropdown...", flush=True)
                select_element.click()
                time.sleep(1)
                print(f"✓ Dropdown opened", flush=True)

                # Find and click the "Parcels" option
                print(f"🔍 Finding Parcels option...", flush=True)
                parcels_option = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, 'option[value="parcels"]')))
                print(f"✓ Found Parcels option", flush=True)

                print(f"🖱️ Clicking Parcels...", flush=True)
                parcels_option.click()
                time.sleep(1)
                print(f"✓ Parcels clicked and selected", flush=True)

                # Now select the county from the county dropdown
                print(f"🔍 Finding county dropdown...", flush=True)
                county_dropdown = wait.until(EC.element_to_be_clickable((By.ID, 'county')))
                print(f"✓ Found county dropdown", flush=True)

                # Click the county dropdown to open it
                print(f"🖱️ Clicking county dropdown...", flush=True)
                county_dropdown.click()
                time.sleep(1)
                print(f"✓ County dropdown opened", flush=True)

                # Find and click the county option
                print(f"🔍 Finding {county_name} option (value='{county_value}')...", flush=True)
                county_option = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, f'option[value="{county_value}"]')))
                print(f"✓ Found {county_name} option", flush=True)

                print(f"🖱️ Clicking {county_name}...", flush=True)
                county_option.click()
                time.sleep(1)
                print(f"✓ {county_name} selected", flush=True)

                # Now select the file version from the file dropdown
                print(f"🔍 Finding file version dropdown...", flush=True)
                file_dropdown = wait.until(EC.element_to_be_clickable((By.ID, 'file')))
                print(f"✓ Found file version dropdown", flush=True)

                # Click the file dropdown to open it
                print(f"🖱️ Clicking file version dropdown...", flush=True)
                file_dropdown.click()
                time.sleep(1)
                print(f"✓ File dropdown opened", flush=True)

                # Select the latest version (first option after "Select download")
                print(f"🔍 Finding latest version option...", flush=True)
                latest_option = wait.until(EC.element_to_be_clickable((By.XPATH, '//select[@id="file"]/option[contains(@value, "s3.amazonaws")][1]')))
                print(f"✓ Found latest version", flush=True)

                print(f"🖱️ Clicking latest version...", flush=True)
                latest_option.click()
                time.sleep(2)
                print(f"✓ Latest version selected", flush=True)

                # Find and click the "Get Data" button
                print(f"🔍 Finding Get Data button...", flush=True)
                get_data_button = wait.until(EC.element_to_be_clickable((By.ID, 'get-data')))
                print(f"✓ Found Get Data button", flush=True)

                print(f"🖱️ Clicking Get Data button...", flush=True)
                get_data_button.click()
                print(f"✓ Get Data button clicked", flush=True)

                print(f"", flush=True)
                print(f"✓ Download initiated: Parcels + {county_name}", flush=True)
                print(f"📁 Download location: {county_folder}", flush=True)
                print(f"⏸️  Waiting for download to complete...", flush=True)
                print(f"", flush=True)

                # Keep the browser open while download completes
                time.sleep(120)  # Wait 2 minutes for download
                driver.quit()
                print(f"✓ Browser closed", flush=True)

            except Exception as e:
                print(f"⚠️ Browser automation error: {str(e)}", flush=True)
                return {
                    "status": "error",
                    "county": county_name,
                    "error": f"Failed to automate browser: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                }

        # Check for ZIP file in Downloads folder first, then county folder
        if not existing_zip:
            downloads_folder = os.path.expanduser("~/Downloads")
            zip_files = []
            zip_path = None

            # Check Downloads folder
            if os.path.exists(downloads_folder):
                downloads_files = [f for f in os.listdir(downloads_folder) if f.endswith('.zip') and 'parcel' in f.lower()]
                if downloads_files:
                    print(f"✓ Found ZIP file in Downloads: {downloads_files[0]}", flush=True)
                    src_path = os.path.join(downloads_folder, downloads_files[0])
                    zip_path = os.path.join(county_folder, downloads_files[0])
                    # Move file from Downloads to county folder
                    print(f"📁 Moving ZIP to county folder...", flush=True)
                    shutil.move(src_path, zip_path)
                    print(f"✓ ZIP moved to: {zip_path}", flush=True)
                    zip_files = [downloads_files[0]]

            # If not in Downloads, check county folder
            if not zip_files:
                zip_files = [f for f in os.listdir(county_folder) if f.endswith('.zip') and 'parcel' in f.lower()]
                if zip_files:
                    print(f"✓ Found ZIP file in county folder: {zip_files[0]}", flush=True)
                    zip_path = os.path.join(county_folder, zip_files[0])

            if zip_files and zip_path:
                print(f"✓ Found ZIP file: {zip_files[0]}", flush=True)
                zip_path = os.path.join(county_folder, zip_files[0])
        else:
            # existing_zip was already moved, so set zip_path directly
            zip_files = [os.path.basename(existing_zip)]
            zip_path = os.path.join(county_folder, zip_files[0])

        if zip_files and zip_path:
            # Extract ZIP to County Shapefiles folder
            print(f"📦 Extracting to County Shapefiles...", flush=True)
            extracted_files = []

            try:
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall(shapefile_folder)
                    extracted_files = zip_ref.namelist()

                print(f"✅ Extracted {len(extracted_files)} files", flush=True)

                # Delete the ZIP file
                print(f"🗑️  Cleaning up...", flush=True)
                os.remove(zip_path)
                print(f"✅ ZIP deleted", flush=True)

                # Prepare result
                result = {
                    "status": "success",
                    "action": "extracted_parcels",
                    "county": county_name,
                    "county_folder": county_folder,
                    "shapefile_folder": shapefile_folder,
                    "files_extracted": extracted_files,
                    "file_count": len(extracted_files),
                    "timestamp": datetime.now().isoformat(),
                    "error": None
                }

                print(f"✅ Complete! {len(extracted_files)} files ready for Skill 2")
                return result

            except Exception as e:
                return {
                    "status": "error",
                    "county": county_name,
                    "county_folder": county_folder,
                    "error": f"Error extracting ZIP: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                }
        else:
            return {
                "status": "waiting",
                "county": county_name,
                "county_folder": county_folder,
                "shapefile_folder": shapefile_folder,
                "message": f"Download parcel ZIP from https://www.nconemap.gov/pages/data-download and save to {county_folder}",
                "instructions": "1. Download ZIP file, 2. Save to county folder, 3. Re-run this skill to extract",
                "timestamp": datetime.now().isoformat()
            }

    except Exception as e:
        return {
            "status": "error",
            "county": county_name,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

if __name__ == "__main__":
    # Get county name from command line argument
    county_name = sys.argv[1] if len(sys.argv) > 1 else input("Enter county name: ")

    result = download_nc_parcels(county_name)

    # Save result JSON
    with open("/tmp/download_nc_parcels_result.json", 'w') as f:
        json.dump(result, f, indent=2)

    # Exit with appropriate code
    sys.exit(0 if result["status"] == "success" else 1)
