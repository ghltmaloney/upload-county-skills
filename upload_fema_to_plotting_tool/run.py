#!/usr/bin/env python3
"""
Skill: Upload FEMA Flood Data to PlottingTool

Converts FEMA shapefiles to individual GeoJSON files and pushes to master.

Usage:
    python3 run.py "[COUNTY_NAME]"

Example:
    python3 run.py "BRUNSWICK COUNTY"

Output:
    - Converts FEMA shapefiles to GeoJSON
    - Uploads to /static/data/
    - Commits and pushes to master
"""

import sys
import os
import json
import subprocess
from pathlib import Path
from datetime import datetime

try:
    import geopandas as gpd
except ImportError:
    print("❌ geopandas required. Install with: pip install geopandas")
    sys.exit(1)


def get_county_folder(county_name):
    """Get county folder path"""
    county_folder_name = county_name.upper().replace(' ', '_')
    if not county_folder_name.endswith('_COUNTY'):
        county_folder_name += '_COUNTY'
    return Path.home() / "Desktop" / county_folder_name


def upload_fema_layers(county_name, plotting_tool_data_dir):
    """Convert and upload FEMA shapefiles as individual GeoJSON files"""
    print(f"🌊 Converting FEMA Flood Data to GeoJSON...")

    county_folder = get_county_folder(county_name)
    county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()

    fema_dir = county_folder / "FEMA"

    if not fema_dir.exists():
        print(f"   ❌ FEMA folder not found: {fema_dir}")
        return False

    # Find all shapefiles in FEMA directory
    shapefiles = list(fema_dir.glob("**/*.shp"))

    if not shapefiles:
        print(f"   ❌ No shapefiles found in FEMA folder")
        return False

    print(f"   Found {len(shapefiles)} FEMA shapefiles, converting individually...")

    success_count = 0
    converted_files = []

    for shapefile in shapefiles:
        try:
            gdf = gpd.read_file(str(shapefile))

            # Skip empty shapefiles (no features)
            if len(gdf) == 0:
                print(f"   ⊘ {shapefile.name}: empty (0 features, skipped)")
                continue

            # Convert to WGS84 if needed
            if gdf.crs and gdf.crs.to_epsg() != 4326:
                gdf = gdf.to_crs(epsg=4326)

            # Create individual output file named after the shapefile
            base_name = shapefile.stem.lower()
            output_file = plotting_tool_data_dir / f"{county_clean}_{base_name}.geojson"

            gdf.to_file(output_file, driver='GeoJSON')

            # Validate that GeoJSON has features
            with open(output_file) as f:
                data = json.load(f)
                feature_count = len(data.get('features', []))
                if feature_count == 0:
                    print(f"   ⊘ {output_file.name}: empty GeoJSON (0 features, skipped)")
                    output_file.unlink()
                    continue

            print(f"   ✓ {output_file.name} ({feature_count} features)")
            converted_files.append(output_file)
            success_count += 1

            # Compress if file is over 50MB
            file_size_mb = output_file.stat().st_size / (1024**2)
            if file_size_mb > 50:
                try:
                    subprocess.run(["gzip", "-k", str(output_file)], check=True, capture_output=True)
                    gz_file = output_file.with_suffix('.geojson.gz')
                    gz_size_mb = gz_file.stat().st_size / (1024**2)
                    print(f"     📦 Compressed to {gz_file.name} ({gz_size_mb:.1f} MB)")
                    converted_files.append(gz_file)
                except Exception as e:
                    print(f"     ⚠️ Compression failed: {e}")

        except Exception as e:
            print(f"   ❌ Error converting {shapefile.name}: {e}")

    if success_count == 0:
        print(f"   ❌ No FEMA layers were successfully converted")
        return False

    print(f"   ✅ Successfully converted {success_count} FEMA layers")
    return True, converted_files


def git_commit_and_push_fema(plotting_tool_path, county_name, converted_files):
    """Commit and push FEMA files to git master"""
    print(f"\n📤 Committing and pushing FEMA files to master...")

    try:
        os.chdir(plotting_tool_path)

        # Stage only FEMA files
        print(f"   Staging {len(converted_files)} FEMA files...")
        for f in converted_files:
            subprocess.run(["git", "add", str(f)], check=True, capture_output=True)
            print(f"   ✓ Staged {f.name}")

        # Commit with FEMA-specific message
        county_display = county_name.replace("_COUNTY", "").replace(" COUNTY", "").title()
        commit_msg = f"feat: {county_display} County FEMA flood data uploaded"

        print(f"   Committing: '{commit_msg}'")
        subprocess.run(["git", "commit", "-m", commit_msg], check=True, capture_output=True)

        # Push to master
        print(f"   Pushing to origin/master...")
        subprocess.run(["git", "push", "origin", "master"], check=True, capture_output=True)

        print(f"   ✅ FEMA files committed and pushed to master")
        return True

    except subprocess.CalledProcessError as e:
        print(f"   ❌ Git error: {e}")
        return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 run.py '[COUNTY_NAME]'")
        print("Example: python3 run.py 'BRUNSWICK COUNTY'")
        sys.exit(1)

    county_name = sys.argv[1].strip()

    print(f"📤 Uploading {county_name} FEMA data to PlottingTool...")
    print(f"=" * 80)

    # Define paths
    plotting_tool_path = Path.home() / ".openclaw/workspace/projects/PlottingTool"
    plotting_tool_data_dir = plotting_tool_path / "static" / "data"

    if not plotting_tool_data_dir.exists():
        print(f"❌ PlottingTool data directory not found: {plotting_tool_data_dir}")
        sys.exit(1)

    # Convert FEMA shapefiles to GeoJSON
    result = upload_fema_layers(county_name, plotting_tool_data_dir)

    if not result or result is False:
        print(f"❌ Failed to convert FEMA layers")
        sys.exit(1)

    success, converted_files = result

    if not success or not converted_files:
        print(f"❌ No FEMA files to upload")
        sys.exit(1)

    # Commit and push
    if git_commit_and_push_fema(plotting_tool_path, county_name, converted_files):
        print(f"\n✅ SUCCESS: {county_name} FEMA data uploaded to PlottingTool")
    else:
        print(f"\n❌ FAILED: Could not commit/push FEMA data")
        sys.exit(1)


if __name__ == "__main__":
    main()
