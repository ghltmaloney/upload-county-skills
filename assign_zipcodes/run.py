#!/usr/bin/env python3
"""
Assign Zip Codes and Cities - Find zip codes and cities for parcels using coordinates
Uses pygris to fetch official US Census Bureau data (ZCTA5 and Places)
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

try:
    import pygris
except ImportError:
    print("Installing pygris...")
    os.system("python3 -m pip install --break-system-packages -q pygris")
    import pygris

def assign_zipcodes(county_name):
    """
    Assign zip codes and cities to parcels using latitude/longitude coordinates
    Uses pygris to download official Census Bureau ZCTA5 and Places data

    Args:
        county_name (str): NC county name (e.g., "FRANKLIN COUNTY")

    Returns:
        dict: Result JSON with status, file path, statistics, etc.
    """
    try:
        # Setup paths
        county_folder_name = county_name.upper().replace(' ', '_')
        county_folder = os.path.join("/home/artie/Desktop", county_folder_name)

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
        print(f"📂 Loading {csv_path}...")
        df = pd.read_csv(csv_path, dtype={'APN': str})
        print(f"✅ Loaded {len(df)} parcels")

        # Convert to GeoDataFrame with point geometries (Longitude first, then Latitude)
        print(f"🌍 Creating point geometries...")
        gdf_points = gpd.GeoDataFrame(
            df,
            geometry=gpd.points_from_xy(df['Longitude'], df['Latitude']),
            crs="EPSG:4326"
        )

        # Download ZCTA5 (ZIP Code Tabulation Areas) for North Carolina
        print(f"📥 Downloading ZCTA5 (ZIP Code) boundaries from US Census...")
        zctas_nc = None
        zcta_col = None

        # Try 2010 with cb=False (only option available)
        try:
            print(f"  • Downloading 2010 ZCTA5...")
            zctas_nc = pygris.zctas(state="NC", cb=False, year=2010)
            if zctas_nc.crs is None:
                zctas_nc = zctas_nc.set_crs("EPSG:4269")
            zctas_nc = zctas_nc.to_crs(gdf_points.crs)
            # 2010 column name is ZCTA5CE10
            zcta_col = 'ZCTA5CE10'
            print(f"✅ Downloaded {len(zctas_nc)} ZCTA5 polygons (2010)")
        except Exception as e:
            print(f"  ⚠️  Could not download 2010 ZCTA5: {str(e)[:80]}")
            zctas_nc = None

        # Download Places (cities/towns) for North Carolina
        print(f"📥 Downloading Places (cities) from US Census...")
        try:
            places_nc = pygris.places(state="NC", cb=True, year=2021)
            places_nc = places_nc.to_crs(gdf_points.crs)
            print(f"✅ Downloaded {len(places_nc)} places")
        except Exception as e:
            print(f"⚠️  Could not download Places data: {e}")
            places_nc = None

        # Initialize columns
        if 'Zip Code' not in df.columns:
            df['Zip Code'] = ''
        if 'City' not in df.columns:
            df['City'] = ''

        # Assign zip codes and cities using spatial join
        zipcodes_assigned = 0
        cities_assigned = 0

        print(f"🔍 Processing {len(gdf_points)} parcels...")

        # Spatial join for ZCTA5 (zip codes)
        if zctas_nc is not None and len(zctas_nc) > 0 and zcta_col is not None:
            print(f"  • Assigning ZIP codes via spatial join...")
            result_zip = gpd.sjoin(
                gdf_points[['geometry']],
                zctas_nc[[zcta_col, 'geometry']],
                how='left',
                predicate='intersects'
            )
            df['Zip Code'] = result_zip[zcta_col].values
            zipcodes_assigned = df['Zip Code'].notna().sum()
            print(f"  ✅ {zipcodes_assigned} zip codes assigned")

        # Spatial join for Places (cities)
        if places_nc is not None and len(places_nc) > 0:
            print(f"  • Assigning cities via spatial join...")
            result_city = gpd.sjoin(
                gdf_points[['geometry']],
                places_nc[['NAME', 'geometry']],
                how='left',
                predicate='intersects'
            )
            df['City'] = result_city['NAME'].values
            cities_assigned = df['City'].notna().sum()
            print(f"  ✅ {cities_assigned} cities assigned")

        # Create Full Address
        print(f"🔨 Constructing full addresses...")
        df['Full Address'] = (df['Address'].fillna('') + ', ' +
                             df['City'].fillna('') + ', ' +
                             df['State'].fillna('') + ' ' +
                             df['Zip Code'].fillna('').astype(str))
        # Clean up extra spaces and commas
        df['Full Address'] = (df['Full Address']
                             .str.replace(r',\s*,', ',', regex=True)
                             .str.replace(r'\s+', ' ', regex=True)
                             .str.strip())

        # Add tags column (same as Zip Code)
        df['tags'] = df['Zip Code'].copy()

        # Populate Market Price $/AC - Internal
        if ('Market Price $/AC - Internal' in df.columns and
            'Land Value' in df.columns and
            'Acreage' in df.columns):
            df['Land Value'] = pd.to_numeric(df['Land Value'], errors='coerce')
            df['Acreage'] = pd.to_numeric(df['Acreage'], errors='coerce')
            df['Market Price $/AC - Internal'] = df['Land Value'] / df['Acreage']
            df['Market Price $/AC - Internal'] = df['Market Price $/AC - Internal'].fillna('')

        # Save updated CSV
        print(f"💾 Saving updated CSV...")
        df.to_csv(csv_path, index=False)
        print(f"✅ Saved {csv_path}")

        # Prepare result
        result = {
            "status": "success",
            "county": county_name,
            "csv_file": csv_path,
            "total_parcels": int(len(df)),
            "zipcodes_assigned": int(zipcodes_assigned),
            "cities_assigned": int(cities_assigned),
            "timestamp": datetime.now().isoformat(),
            "error": None
        }

        return result

    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        return {
            "status": "error",
            "county": county_name,
            "error": str(e),
            "traceback": tb
        }

if __name__ == "__main__":
    county_name = sys.argv[1] if len(sys.argv) > 1 else input("Enter county name: ")

    result = assign_zipcodes(county_name)

    # Save result JSON
    with open("/tmp/assign_zipcodes_result.json", 'w') as f:
        json.dump(result, f, indent=2)

    # Print result
    print("\n" + json.dumps(result, indent=2))

    sys.exit(0 if result["status"] == "success" else 1)
