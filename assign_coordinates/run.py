#!/usr/bin/env python3
"""
Assign Coordinates - Extract and assign latitude/longitude from shapefile
Populates Latitude and Longitude columns from parcel geometries
"""

import geopandas as gpd
import pandas as pd
import json
import os
import sys
from datetime import datetime
import warnings
from tqdm import tqdm

warnings.filterwarnings("ignore")

def assign_coordinates(county_name):
    """
    Assign latitude and longitude from shapefile to CSV

    Args:
        county_name (str): NC county name (e.g., "ALAMANCE COUNTY")

    Returns:
        dict: Result JSON with status, file path, statistics, etc.
    """
    try:
        # Setup paths
        county_folder_name = county_name.upper().replace(' ', '_')
        county_folder = os.path.join(os.path.join(os.path.expanduser("~"), "Desktop"), county_folder_name)
        shapefile_folder = os.path.join(county_folder, "County Shapefiles")

        # Find the CSV file (most recent)
        csv_files = [f for f in os.listdir(county_folder) if f.startswith(f"NC_{county_folder_name}") and f.endswith('.csv')]
        if not csv_files:
            return {
                "status": "error",
                "county": county_name,
                "error": f"No CSV file found in {county_folder}"
            }
        csv_path = os.path.join(county_folder, sorted(csv_files)[-1])

        # Load CSV
        print(f"📂 Loading CSV...", flush=True)
        df = pd.read_csv(csv_path, dtype={'APN': str})
        print(f"✅ Loaded {len(df)} parcels", flush=True)

        # Find the shapefile (search for *_parcels_poly.shp)
        shapefile_path = None
        for file in os.listdir(shapefile_folder):
            if file.endswith('_parcels_poly.shp'):
                shapefile_path = os.path.join(shapefile_folder, file)
                break

        if not shapefile_path or not os.path.exists(shapefile_path):
            return {
                "status": "error",
                "county": county_name,
                "error": f"Shapefile not found in {shapefile_folder}"
            }

        # Load shapefile
        print(f"📂 Loading shapefile...", flush=True)
        gdf = gpd.read_file(shapefile_path)
        print(f"✅ Loaded {len(gdf)} parcel geometries", flush=True)

        # Convert to lat/lon if needed (EPSG:4326)
        if gdf.crs and gdf.crs != 'EPSG:4326':
            print(f"🔄 Reprojecting to EPSG:4326 (lat/lon)...", flush=True)
            gdf = gdf.to_crs('EPSG:4326')

        # Initialize columns if they don't exist (as float, not string)
        if 'Latitude' not in df.columns:
            df['Latitude'] = None
        if 'Longitude' not in df.columns:
            df['Longitude'] = None

        # Ensure columns are float type
        df['Latitude'] = df['Latitude'].astype('float64', errors='ignore')
        df['Longitude'] = df['Longitude'].astype('float64', errors='ignore')

        # Assign coordinates
        print(f"🌍 Assigning coordinates from shapefile...", flush=True)
        coordinates_assigned = 0

        # Try PARNO first (primary APN column), then ALTPARNO as fallback
        apn_col = 'PARNO'
        print(f"✓ Attempting to match with '{apn_col}'...", flush=True)

        matched_count_parno = 0
        for i in range(len(df)):
            apn_str = str(df.loc[df.index[i], 'APN']).strip()
            matching = gdf[gdf[apn_col].astype(str).str.strip() == apn_str]
            if len(matching) > 0:
                matched_count_parno += 1
                break

        # If PARNO doesn't work, try ALTPARNO
        if matched_count_parno == 0:
            apn_col = 'ALTPARNO'
            print(f"✓ PARNO yielded no matches, using '{apn_col}' instead", flush=True)
        else:
            print(f"✓ Using column '{apn_col}' for APN matching", flush=True)

        # Precompute APN -> centroid once (O(1) lookups instead of an O(n*m)
        # per-row scan of the whole shapefile, which is impractical for large
        # counties).
        _apns = gdf[apn_col].astype(str).str.strip()
        _cents = gdf.geometry.centroid
        apn_to_centroid = {}
        for _apn, _c in zip(_apns, _cents):
            if _apn and _apn not in apn_to_centroid and _c is not None and not _c.is_empty:
                apn_to_centroid[_apn] = (float(_c.y), float(_c.x))

        for i in tqdm(range(len(df)), desc="Assigning coordinates", unit="parcel"):
            apn_str = str(df.loc[df.index[i], 'APN']).strip()
            hit = apn_to_centroid.get(apn_str)
            if hit:
                df.at[df.index[i], 'Latitude'] = hit[0]
                df.at[df.index[i], 'Longitude'] = hit[1]
                coordinates_assigned += 1

        # Ensure columns are float before saving
        df['Latitude'] = pd.to_numeric(df['Latitude'], errors='coerce')
        df['Longitude'] = pd.to_numeric(df['Longitude'], errors='coerce')

        # Save updated CSV
        print(f"💾 Saving updated CSV...", flush=True)
        df.to_csv(csv_path, index=False, float_format='%.8f')
        print(f"✅ Assigned {coordinates_assigned} coordinates", flush=True)

        # Prepare result
        result = {
            "status": "success",
            "county": county_name,
            "csv_file": csv_path,
            "total_parcels": int(len(df)),
            "coordinates_assigned": int(coordinates_assigned),
            "timestamp": datetime.now().isoformat(),
            "error": None
        }

        print(f"✅ Complete!")
        print(json.dumps(result, indent=2))

        return result

    except Exception as e:
        return {
            "status": "error",
            "county": county_name,
            "error": str(e)
        }

if __name__ == "__main__":
    county_name = sys.argv[1] if len(sys.argv) > 1 else input("Enter county name: ")

    result = assign_coordinates(county_name)

    # Save result JSON
    with open("/tmp/assign_coordinates_result.json", 'w') as f:
        json.dump(result, f, indent=2)

    sys.exit(0 if result["status"] == "success" else 1)
