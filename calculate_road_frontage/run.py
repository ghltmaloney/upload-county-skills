#!/usr/bin/env python3
"""
Calculate Road Frontage - OSM Street-based road frontage calculation
Calculates road frontage for all parcels and updates CSV with results
"""

import geopandas as gpd
from shapely.geometry import LineString
import osmnx as ox
import pandas as pd
import numpy as np
from tqdm import tqdm
import warnings
import json
import os
import sys
from datetime import datetime

warnings.filterwarnings("ignore")

def calculate_full_road_frontage(parcel, streets_df, all_parcels_df, road_distance_threshold=50, neighbor_buffer_size=0.02):
    """Calculate road frontage for a parcel"""
    parcel_boundary = parcel.boundary

    # Get immediate neighbors
    idx = all_parcels_df.sindex.query(parcel, predicate='touches')
    neighbors = all_parcels_df.iloc[idx].unary_union if len(idx) > 0 else None

    if neighbors is not None:
        neighbor_buffer = neighbors.buffer(neighbor_buffer_size)
        frontage_candidates_geom = parcel_boundary.difference(neighbor_buffer)
    else:
        frontage_candidates_geom = parcel_boundary

    if frontage_candidates_geom.is_empty:
        return 0

    minx, miny, maxx, maxy = parcel.bounds
    nearby_streets = streets_df.cx[minx-100:maxx+100, miny-100:maxy+100].unary_union

    final_frontage_segments = []
    parts = frontage_candidates_geom.geoms if hasattr(frontage_candidates_geom, 'geoms') else [frontage_candidates_geom]

    for part in parts:
        if not nearby_streets.is_empty and part.distance(nearby_streets) < road_distance_threshold:
            final_frontage_segments.append(part)

    total_frontage = sum(seg.length for seg in final_frontage_segments)

    # Memory cleanup
    del neighbors, frontage_candidates_geom, nearby_streets
    return total_frontage

def calculate_road_frontage(county_name):
    """
    Calculate road frontage for all parcels in a county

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

        # Load CSV with parcel data
        print(f"📂 Loading parcel data from CSV...", flush=True)
        # Read zip-like columns as text so numeric ZIPs ("29307") don't
        # round-trip through float and gain a trailing ".0".
        prospects = pd.read_csv(csv_path, dtype={'APN': str, 'Zip Code': str,
                                                 'Mailing Zip Code': str, 'tags': str})
        print(f"✅ Loaded {len(prospects)} parcels", flush=True)

        # Get county part for shapefile
        county_part = county_name.replace(" COUNTY", "").lower().replace(" ", "")
        shapefile_path = os.path.join(shapefile_folder, f"nc_{county_part}_parcels_poly.shp")

        if not os.path.exists(shapefile_path):
            return {
                "status": "error",
                "county": county_name,
                "error": f"Shapefile not found: {shapefile_path}"
            }

        # Load county boundary from Skill 6 (more reliable than geocoding)
        print(f"📥 Loading county boundary from Skill 6...", flush=True)
        county_boundaries_folder = os.path.join(county_folder, "County Boundaries")
        county_part = county_name.replace(" COUNTY", "").lower().replace(" ", "_")
        boundary_path = os.path.join(county_boundaries_folder, f"{county_part}_county_boundary.shp")

        if not os.path.exists(boundary_path):
            return {
                "status": "error",
                "county": county_name,
                "error": f"County boundary shapefile not found: {boundary_path}. Run Skill 6 first."
            }

        county_boundary = gpd.read_file(boundary_path)
        # Reproject to EPSG:4326 for OSM download
        if county_boundary.crs != 'EPSG:4326':
            county_boundary = county_boundary.to_crs('EPSG:4326')

        polygon = county_boundary.geometry[0]
        print(f"📥 Downloading OSM street data for {county_name}...", flush=True)
        ox.settings.use_cache = False
        graph = ox.graph_from_polygon(polygon, network_type="drive")
        shapefile_streets = ox.graph_to_gdfs(graph, nodes=False)
        print(f"✅ Downloaded {len(shapefile_streets)} street segments", flush=True)

        # Load parcel shapefile
        print(f"📂 Loading parcel shapefile...", flush=True)
        shapefile_parcels = gpd.read_file(shapefile_path)
        print(f"✅ Loaded {len(shapefile_parcels)} parcel geometries", flush=True)

        # The frontage thresholds (meters) require a projected CRS. If the
        # parcels are geographic (degrees), reproject to a metric CRS.
        if shapefile_parcels.crs and shapefile_parcels.crs.is_geographic:
            metric_crs = 32617  # UTM 17N (meters) — covers the Carolinas
            print(f"🔄 Reprojecting parcels to metric CRS {metric_crs}...", flush=True)
            shapefile_parcels = shapefile_parcels.to_crs(metric_crs)

        # Precompute APN -> geometry once (O(1) lookups, not a per-row scan).
        apn_to_geom = {}
        for _col in ['ALTPARNO', 'PARNO']:
            if _col in shapefile_parcels.columns:
                for _a, _g in zip(shapefile_parcels[_col].astype(str), shapefile_parcels.geometry):
                    if _a and _a not in apn_to_geom:
                        apn_to_geom[_a] = _g

        # Start with ALTPARNO, will fall back to PARNO if no matches
        apn_col = 'ALTPARNO'
        print(f"✓ Using column '{apn_col}' for APN matching", flush=True)

        # Reproject if needed
        if shapefile_streets.crs != shapefile_parcels.crs:
            print(f"🔄 Reprojecting streets to match parcels CRS...", flush=True)
            shapefile_streets = shapefile_streets.to_crs(shapefile_parcels.crs)

        # Check bounds overlap
        streets_bounds = shapefile_streets.total_bounds
        parcels_bounds = shapefile_parcels.total_bounds
        solapan = (
            streets_bounds[0] <= parcels_bounds[2] and
            streets_bounds[2] >= parcels_bounds[0] and
            streets_bounds[1] <= parcels_bounds[3] and
            streets_bounds[3] >= parcels_bounds[1]
        )
        print(f"Bounds overlap: {solapan}", flush=True)
        print(f"Valid parcels: {shapefile_parcels.is_valid.sum()}/{len(shapefile_parcels)}", flush=True)
        print(f"Valid streets: {shapefile_streets.is_valid.sum()}/{len(shapefile_streets)}", flush=True)

        # Calculate road frontage
        print(f"🛣️  Calculating road frontage for {len(prospects)} parcels...", flush=True)
        frontage_count = 0
        frontage_values = []

        for i in tqdm(range(len(prospects)), desc="Road Frontage"):
            # Only calculate if empty or zero
            if pd.isna(prospects['Road Frontage'].iloc[i]) or prospects['Road Frontage'].iloc[i] == 0:
                apn_value = prospects['APN'].iloc[i]

                # O(1) APN -> geometry lookup (precomputed dict)
                geometria = apn_to_geom.get(str(apn_value))
                if geometria is not None:

                    try:
                        frontage = calculate_full_road_frontage(
                            geometria,
                            shapefile_streets,
                            shapefile_parcels
                        )
                        prospects.at[prospects.index[i], 'Road Frontage'] = round(frontage, 2)
                        frontage_count += 1
                        if frontage > 0:
                            frontage_values.append(frontage)
                    except Exception as e:
                        pass  # Skip on error

            # Save progress every 1000 rows
            if (i + 1) % 1000 == 0:
                prospects.to_csv(csv_path, index=False, float_format='%.8f')
                print(f"💾 Saved progress at row {i + 1}/{len(prospects)}", flush=True)

        # Second pass: recalculate with buffer=0.03 for parcels with 0 frontage
        print(f"🔄 Second pass: recalculating parcels with 0 frontage using buffer=0.03...", flush=True)
        second_pass_count = 0
        for i in tqdm(range(len(prospects)), desc="Road Frontage (Pass 2)"):
            # Only recalculate if Road Frontage is 0
            if prospects['Road Frontage'].iloc[i] == 0:
                apn_value = prospects['APN'].iloc[i]

                # O(1) APN -> geometry lookup (precomputed dict)
                geometria = apn_to_geom.get(str(apn_value))
                if geometria is not None:

                    try:
                        frontage = calculate_full_road_frontage(
                            geometria,
                            shapefile_streets,
                            shapefile_parcels,
                            neighbor_buffer_size=0.03
                        )
                        if frontage > 0:
                            prospects.at[prospects.index[i], 'Road Frontage'] = round(frontage, 2)
                            second_pass_count += 1
                            if frontage > 0:
                                frontage_values.append(frontage)
                    except Exception as e:
                        pass  # Skip on error

        # Save updated CSV
        print(f"💾 Saving updated CSV...", flush=True)
        prospects.to_csv(csv_path, index=False)
        # Sidecar: APN -> Road Frontage, so the result can be merged back into
        # a clean master by APN even if the in-place save misaligns columns.
        try:
            prospects[['APN', 'Road Frontage']].to_csv(
                '/tmp/spartanburg_frontage.csv', index=False)
            print(f"💾 Wrote frontage sidecar /tmp/spartanburg_frontage.csv", flush=True)
        except Exception as _e:
            print(f"⚠️ sidecar failed: {_e}", flush=True)
        print(f"✅ Calculated {frontage_count} road frontage values", flush=True)
        print(f"✅ Recalculated {second_pass_count} additional parcels with buffer=0.03", flush=True)

        # Calculate statistics
        avg_frontage = np.mean(frontage_values) if frontage_values else 0
        min_frontage = np.min(frontage_values) if frontage_values else 0
        max_frontage = np.max(frontage_values) if frontage_values else 0

        # Prepare result
        result = {
            "status": "success",
            "county": county_name,
            "csv_file": csv_path,
            "total_parcels": len(prospects),
            "frontage_calculated": frontage_count,
            "parcels_with_frontage": len(frontage_values),
            "average_frontage": round(avg_frontage, 2),
            "min_frontage": round(min_frontage, 2),
            "max_frontage": round(max_frontage, 2),
            "timestamp": datetime.now().isoformat(),
            "error": None
        }

        print(f"✅ Complete!")
        print(json.dumps(result, indent=2))

        return result

    except Exception as e:
        error_msg = str(e)
        print(f"❌ ERROR: {error_msg}", flush=True)
        import traceback
        print(f"Traceback: {traceback.format_exc()}", flush=True)
        return {
            "status": "error",
            "county": county_name,
            "error": error_msg
        }

if __name__ == "__main__":
    county_name = sys.argv[1] if len(sys.argv) > 1 else input("Enter county name: ")

    result = calculate_road_frontage(county_name)

    # Save result JSON
    with open("/tmp/calculate_road_frontage_result.json", 'w') as f:
        json.dump(result, f, indent=2)

    sys.exit(0 if result["status"] == "success" else 1)
