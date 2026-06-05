#!/usr/bin/env python3
"""
Download Sewer Data - Automatically search and download sewer lines and manholes
Progressive search: county-level first, then city-level if needed
"""

import os
import sys
import json
import zipfile
import io
import pandas as pd
from datetime import datetime
from urllib.parse import quote
import requests

def get_cities_in_county(county_name):
    """
    Extract unique cities from the county's CSV file
    """
    try:
        county_folder_name = county_name.upper().replace(' ', '_')
        county_folder = os.path.join("/home/artie/Desktop", county_folder_name)

        csv_files = [f for f in os.listdir(county_folder) if f.startswith(f"NC_{county_folder_name}") and f.endswith('.csv')]
        if not csv_files:
            return []

        csv_path = os.path.join(county_folder, sorted(csv_files)[-1])
        df = pd.read_csv(csv_path, dtype={'APN': str})

        cities = df['City'].dropna()
        cities = cities[cities.notna() & (cities != '')]
        cities = list(set(cities))
        cities.sort()

        return cities[:5]  # Limit to first 5 cities
    except Exception as e:
        print(f"⚠️ Could not extract cities: {e}", flush=True)
        return []

def search_and_download_sewer(county_name, sewer_folder):
    """
    Search for sewer lines and manholes - county first, then cities
    Try to download from multiple sources
    """
    downloaded_files = []
    county_part = county_name.split()[0]

    # Try county-level sources
    print(f"\n🔍 Step 1: Searching county-level sewer data (NC only)...", flush=True)

    # Search ArcGIS Online for county sewer data (NC-focused)
    try:
        county_searches = [
            f"{county_part} county NC sewer lines",
            f"{county_part} county NC sewer",
            f"{county_part} North Carolina sewer",
            f"{county_part} NC sanitary sewer",
            f"NC {county_part} sewer infrastructure",
        ]

        for search_term in county_searches:
            print(f"   Searching: {search_term}", flush=True)
            agol_url = f"https://www.arcgis.com/sharing/rest/search?q={quote(search_term)}&f=json&num=10"

            try:
                response = requests.get(agol_url, timeout=10)
                data = response.json()

                if data.get('results'):
                    for result in data['results']:
                        if 'sewer' in result.get('title', '').lower() or 'manhole' in result.get('title', '').lower():
                            print(f"   ✓ Found: {result.get('title')}", flush=True)

                            # Try to download from Feature Service
                            if result.get('type') == 'Feature Service':
                                download_from_feature_service(result.get('url'), sewer_folder, result.get('title'), county_name, downloaded_files)
            except:
                continue
    except Exception as e:
        print(f"   ⚠️ County search error: {e}", flush=True)

    # If nothing found, try city-level
    if not downloaded_files:
        print(f"\n🏙️ Step 2: Searching city-level sewer data...", flush=True)
        cities = get_cities_in_county(county_name)

        for city in cities:
            print(f"   Searching: {city} NC sewer", flush=True)
            try:
                agol_url = f"https://www.arcgis.com/sharing/rest/search?q={quote(f'{city} NC sewer')}&f=json&num=5"
                response = requests.get(agol_url, timeout=10)
                data = response.json()

                if data.get('results'):
                    for result in data['results']:
                        if 'sewer' in result.get('title', '').lower() or 'manhole' in result.get('title', '').lower():
                            print(f"   ✓ Found: {result.get('title')}", flush=True)

                            if result.get('type') == 'Feature Service':
                                download_from_feature_service(result.get('url'), sewer_folder, result.get('title'), county_name, downloaded_files)
            except:
                continue

    return downloaded_files

def validate_nc_coordinates(geojson_data):
    """
    Validate that GeoJSON data is actually for North Carolina
    NC bounds: lon -84 to -75, lat 33 to 37
    """
    try:
        features = geojson_data.get('features', [])
        if not features:
            return False

        for feature in features[:100]:  # Check first 100 features
            coords = None
            geometry = feature.get('geometry', {})

            if geometry.get('type') == 'Point':
                coords = geometry.get('coordinates')
            elif geometry.get('type') in ['LineString', 'Polygon']:
                coords_list = geometry.get('coordinates', [])
                if coords_list:
                    coords = coords_list[0] if geometry.get('type') == 'Polygon' else coords_list[0]

            if coords:
                lon, lat = coords[0], coords[1]
                # NC bounds check
                if -84 <= lon <= -75 and 33 <= lat <= 37:
                    return True

        return False
    except:
        return False

def download_from_feature_service(service_url, output_folder, title, county_name, downloaded_files):
    """
    Download GeoJSON data from ArcGIS Feature Service (with NC and county validation)
    """
    try:
        # Try to query the Feature Service
        layer_url = f"{service_url}/0"
        params = {
            'where': '1=1',
            'outFields': '*',
            'f': 'geojson',
            'returnGeometry': 'true'
        }

        response = requests.get(f"{layer_url}/query", params=params, timeout=30)

        if response.status_code == 200:
            geojson_data = response.json()

            if geojson_data.get('features'):
                # VALIDATE 1: Check if data is actually for North Carolina
                if not validate_nc_coordinates(geojson_data):
                    print(f"      ⚠️ Skipped {title} - not North Carolina data", flush=True)
                    return

                # VALIDATE 2: Check if data is for the correct county
                county_keywords = [county_name.lower(), county_name.split()[0].lower()]
                title_lower = title.lower()

                if not any(keyword in title_lower for keyword in county_keywords):
                    print(f"      ⚠️ Skipped {title} - appears to be from different county, not {county_name}", flush=True)
                    return

                filename = f"sewer_{len(downloaded_files)+1}.geojson"
                filepath = os.path.join(output_folder, filename)

                with open(filepath, 'w') as f:
                    json.dump(geojson_data, f)

                downloaded_files.append({
                    "file": filename,
                    "source": title,
                    "features": len(geojson_data['features']),
                    "county": county_name,
                    "state": "NC"
                })

                print(f"      ✅ Downloaded {len(geojson_data['features'])} features from {county_name} County to {filename}", flush=True)
    except Exception as e:
        print(f"      ⚠️ Download error: {e}", flush=True)

def download_sewer_data(county_name):
    """
    Main function to search and download sewer data
    """
    try:
        print(f"📂 Searching for sewer data for {county_name}...", flush=True)

        county_folder_name = county_name.upper().replace(' ', '_')
        county_folder = os.path.join("/home/artie/Desktop", county_folder_name)

        # Ensure county folder exists
        if not os.path.exists(county_folder):
            os.makedirs(county_folder)

        # Create Sewer folder
        sewer_folder = os.path.join(county_folder, "Sewer Lines and Manholes")
        if not os.path.exists(sewer_folder):
            os.makedirs(sewer_folder)

        print(f"📍 Created sewer folder: {sewer_folder}", flush=True)

        # Search and download
        downloaded_files = search_and_download_sewer(county_name, sewer_folder)

        if downloaded_files:
            print(f"\n✅ Downloaded {len(downloaded_files)} sewer data file(s)", flush=True)
        else:
            print(f"\n⚠️ No sewer data files found in online sources", flush=True)

        result = {
            "status": "success" if downloaded_files else "partial",
            "action": "downloaded_sewer_data" if downloaded_files else "searched_sewer_data",
            "county": county_name,
            "sewer_folder": sewer_folder,
            "downloaded_files": downloaded_files,
            "files_count": len(downloaded_files),
            "instructions": f"Sewer data saved to: {sewer_folder}" if downloaded_files else f"No online sewer data found. Manually place shapefiles in: {sewer_folder}",
            "timestamp": datetime.now().isoformat(),
            "error": None
        }

        return result

    except Exception as e:
        return {
            "status": "error",
            "county": county_name,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

if __name__ == "__main__":
    county_name = sys.argv[1] if len(sys.argv) > 1 else input("Enter county name: ")

    result = download_sewer_data(county_name)

    # Save result JSON
    with open("/tmp/download_sewer_data_result.json", 'w') as f:
        json.dump(result, f, indent=2)

    print(json.dumps(result, indent=2))

    sys.exit(0 if result["status"] in ["success", "partial"] else 1)
