#!/usr/bin/env python3
"""
Create County Boundaries Shapefile - Extract NC county boundary and save as shapefile
Downloads county boundaries from US Census data
"""

import geopandas as gpd
import os
import sys
import json
from datetime import datetime
import warnings

warnings.filterwarnings("ignore")

def create_county_boundaries_shp(county_name):
    """
    Create a county boundaries shapefile for a specific NC county

    Args:
        county_name (str): NC county name (e.g., "ALAMANCE COUNTY")

    Returns:
        dict: Result JSON with status, file path, statistics, etc.
    """
    try:
        # Setup paths
        county_folder_name = county_name.upper().replace(' ', '_')
        county_folder = os.path.join("/home/artie/Desktop", county_folder_name)

        # Create County Boundaries subfolder
        boundaries_folder = os.path.join(county_folder, "County Boundaries")
        if not os.path.exists(boundaries_folder):
            os.makedirs(boundaries_folder)

        output_shp_path = os.path.join(boundaries_folder, f"{county_folder_name.lower()}_boundary.shp")

        print(f"📂 Creating county boundaries shapefile for {county_name}...", flush=True)

        # Download US Census county boundaries
        print(f"📍 Downloading US Census county boundaries (TIGER 2023)...", flush=True)
        counties_url = "https://www2.census.gov/geo/tiger/TIGER2023/COUNTY/tl_2023_us_county.zip"
        all_counties = gpd.read_file(counties_url)

        # Filter for North Carolina and specific county
        # Extract county name by removing " COUNTY" suffix
        county_name_part = county_name.replace(" COUNTY", "").upper()
        county_boundary = all_counties[
            (all_counties['STATEFP'] == '37') &
            (all_counties['NAME'].str.upper() == county_name_part)
        ]

        if county_boundary.empty:
            return {
                "status": "error",
                "county": county_name,
                "error": f"County {county_name} not found in Census data"
            }

        # Save as shapefile
        print(f"💾 Saving county boundary shapefile...", flush=True)
        county_boundary.to_file(output_shp_path, driver='ESRI Shapefile')

        result = {
            "status": "success",
            "county": county_name,
            "shapefile_path": output_shp_path,
            "boundaries_folder": boundaries_folder,
            "boundary_features": len(county_boundary),
            "area_sqmi": round(county_boundary.geometry.area.sum() / (5280**2), 2),
            "crs": str(county_boundary.crs),
            "columns": list(county_boundary.columns),
            "timestamp": datetime.now().isoformat(),
            "error": None
        }

        print(f"✅ Created county boundaries shapefile", flush=True)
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

    result = create_county_boundaries_shp(county_name)

    # Save result JSON
    with open("/tmp/create_county_boundaries_shp_result.json", 'w') as f:
        json.dump(result, f, indent=2)

    sys.exit(0 if result["status"] == "success" else 1)
