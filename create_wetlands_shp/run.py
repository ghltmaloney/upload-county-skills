#!/usr/bin/env python3
"""
Create Wetlands Shapefile - Extract NC wetlands data and save as shapefile
Downloads wetlands data from NC geodatabase and clips to county boundary
"""

import geopandas as gpd
import os
import sys
import json
from datetime import datetime
import warnings

warnings.filterwarnings("ignore")

def create_wetlands_shp(county_name):
    """
    Create a wetlands shapefile for a specific NC county

    Args:
        county_name (str): NC county name (e.g., "ALAMANCE COUNTY")

    Returns:
        dict: Result JSON with status, file path, statistics, etc.
    """
    try:
        # Setup paths
        county_folder_name = county_name.upper().replace(' ', '_')
        county_folder = os.path.join("/home/artie/Desktop", county_folder_name)

        # Create County Wetlands subfolder
        wetlands_folder = os.path.join(county_folder, "County Wetlands")
        if not os.path.exists(wetlands_folder):
            os.makedirs(wetlands_folder)

        output_shp_path = os.path.join(wetlands_folder, f"{county_folder_name.lower()}_wetlands.shp")

        print(f"📂 Creating wetlands shapefile for {county_name}...", flush=True)

        # Load county boundary from Skill 7 output
        print(f"📍 Loading county boundary from Skill 7...", flush=True)
        county_folder_name = county_name.upper().replace(' ', '_')
        boundaries_folder = os.path.join(county_folder, "County Boundaries")
        boundary_shp_path = os.path.join(boundaries_folder, f"{county_folder_name.lower()}_boundary.shp")

        if os.path.exists(boundary_shp_path):
            # Load boundary from Skill 7
            county_boundary = gpd.read_file(boundary_shp_path)
            print(f"✓ Loaded boundary from Skill 7", flush=True)
        else:
            # Fallback: Download from US Census data if boundary doesn't exist
            print(f"⚠️ Boundary shapefile not found. Downloading from US Census...", flush=True)
            counties_url = "https://www2.census.gov/geo/tiger/TIGER2023/COUNTY/tl_2023_us_county.zip"
            all_counties = gpd.read_file(counties_url)

            # Filter for North Carolina and specific county
            county_name_part = county_name.split()[0]  # Get first word (e.g., "ALAMANCE" from "ALAMANCE COUNTY")
            county_boundary = all_counties[
                (all_counties['STATEFP'] == '37') &
                (all_counties['NAME'].str.upper() == county_name_part.upper())
            ]

            if county_boundary.empty:
                return {
                    "status": "error",
                    "county": county_name,
                    "error": f"County {county_name} not found in Census data. Please run Skill 7 first."
                }

        # Load wetlands from local NC geodatabase
        print(f"🌊 Loading wetlands from local geodatabase...", flush=True)

        # Path to local geodatabase
        home_dir = os.path.expanduser("~")
        gdb_path = os.path.join(home_dir, "Downloads", "NC_geodatabase_wetlands.gdb")

        if not os.path.exists(gdb_path):
            return {
                "status": "error",
                "county": county_name,
                "error": f"NC geodatabase not found at {gdb_path}",
                "instructions": "Place NC_geodatabase_wetlands.gdb in ~/Downloads/ folder"
            }

        try:
            # Load wetlands layer from geodatabase
            print(f"📥 Loading NC_Wetlands layer from geodatabase...", flush=True)

            # First, get the CRS from the geodatabase
            temp_wetlands = gpd.read_file(gdb_path, layer='NC_Wetlands', rows=1)
            gdb_crs = temp_wetlands.crs

            # Read with mask to clip to county boundary
            print(f"✂️ Clipping wetlands to {county_name} boundary...", flush=True)
            wetlands = gpd.read_file(
                gdb_path,
                layer='NC_Wetlands',
                mask=county_boundary.to_crs(gdb_crs),
                engine='pyogrio'
            )

            if wetlands.empty:
                print(f"⚠️ No wetlands found within {county_name} boundary", flush=True)
                return {
                    "status": "success",
                    "county": county_name,
                    "wetlands_found": 0,
                    "message": f"No wetlands data available for {county_name}",
                    "timestamp": datetime.now().isoformat(),
                    "error": None
                }

            # Save as shapefile
            print(f"💾 Saving {len(wetlands)} wetland features as shapefile...", flush=True)
            wetlands.to_file(output_shp_path, driver='ESRI Shapefile')

            result = {
                "status": "success",
                "county": county_name,
                "shapefile_path": output_shp_path,
                "wetlands_folder": wetlands_folder,
                "wetlands_found": len(wetlands),
                "columns": list(wetlands.columns),
                "timestamp": datetime.now().isoformat(),
                "error": None
            }

            print(f"✅ Created wetlands shapefile with {len(wetlands)} features", flush=True)
            return result

        except Exception as e:
            return {
                "status": "error",
                "county": county_name,
                "error": str(e),
                "gdb_path": gdb_path
            }

    except Exception as e:
        return {
            "status": "error",
            "county": county_name,
            "error": str(e)
        }

if __name__ == "__main__":
    county_name = sys.argv[1] if len(sys.argv) > 1 else input("Enter county name: ")

    result = create_wetlands_shp(county_name)

    # Save result JSON
    with open("/tmp/create_wetlands_shp_result.json", 'w') as f:
        json.dump(result, f, indent=2)

    print(json.dumps(result, indent=2))

    sys.exit(0 if result["status"] in ["success", "warning"] else 1)
