#!/usr/bin/env python3
"""
Upload Only Parcel Boundaries to PlottingTool

Converts parcel shapefile to GeoJSON, optionally compresses it, and pushes to git.

Usage:
    python3 run.py "[COUNTY_NAME]"

Example:
    python3 run.py "DURHAM COUNTY"

Output:
    - Uploads GeoJSON to /home/artie/.openclaw/workspace/projects/PlottingTool/static/data/
    - Commits and pushes to git master
"""

import sys
import os
import subprocess
import json
import gzip
from pathlib import Path
from datetime import datetime

try:
    import geopandas as gpd
    import pandas as pd
except ImportError:
    print("❌ geopandas required. Install with: pip install geopandas")
    sys.exit(1)


def convert_timestamps_in_gdf(gdf):
    """Convert Timestamp objects to ISO strings in GeoDataFrame"""
    for col in gdf.columns:
        if gdf[col].dtype == 'object':
            gdf[col] = gdf[col].apply(
                lambda x: x.isoformat() if isinstance(x, pd.Timestamp) else x
            )
    return gdf


def get_county_folder(county_name):
    """Get county folder path"""
    county_folder_name = county_name.upper().replace(' ', '_')
    if not county_folder_name.endswith('_COUNTY'):
        county_folder_name += '_COUNTY'
    return Path.home() / "Desktop" / county_folder_name


def upload_parcel_boundaries(county_name, plotting_tool_data_dir, compress=True):
    """Upload parcel boundaries layer"""
    print(f"📦 Uploading Parcel Boundaries...")

    county_folder = get_county_folder(county_name)
    county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()
    county_part = county_name.split()[0].lower()

    shapefiles_dir = county_folder / "County Shapefiles"
    shapefile = shapefiles_dir / f"nc_{county_part}_parcels_poly.shp"

    if not shapefile.exists():
        print(f"   ❌ Parcel shapefile not found: {shapefile}")
        return False

    try:
        # Read and convert shapefile to GeoJSON
        print(f"   Reading shapefile: {shapefile.name}")
        gdf = gpd.read_file(str(shapefile))

        # Ensure WGS84 (EPSG:4326)
        if gdf.crs and gdf.crs.to_epsg() != 4326:
            print(f"   Reprojecting to WGS84...")
            gdf = gdf.to_crs(epsg=4326)

        # Convert Timestamp objects to strings to avoid JSON serialization errors
        gdf = convert_timestamps_in_gdf(gdf)

        output_file = plotting_tool_data_dir / f"{county_clean}_parcels.geojson"
        print(f"   Converting to GeoJSON...")
        gdf.to_file(str(output_file), driver='GeoJSON')

        file_size_mb = output_file.stat().st_size / (1024**2)
        print(f"   ✓ Created: {output_file.name} ({len(gdf):,} features, {file_size_mb:.1f} MB)")

        # Compress if requested and file is over 50MB
        if compress and file_size_mb > 50:
            print(f"   Compressing (file > 50MB)...")
            try:
                subprocess.run(["gzip", "-k", str(output_file)], check=True, capture_output=True)
                gz_file = output_file.with_suffix('.geojson.gz')
                gz_size = gz_file.stat().st_size / (1024**2)
                print(f"   ✓ Compressed: {gz_file.name} ({gz_size:.1f} MB)")

                # If compressed file is over 100MB, simplify and recompress
                if gz_size > 100:
                    print(f"   ⚠️ Compressed file exceeds 100MB ({gz_size:.1f} MB)")
                    print(f"   Simplifying geometries (tolerance: 0.005°)...")

                    # Read GeoJSON, simplify, and rewrite
                    gdf_simplified = gpd.read_file(str(output_file))
                    gdf_simplified['geometry'] = gdf_simplified.geometry.simplify(0.005)
                    gdf_simplified = convert_timestamps_in_gdf(gdf_simplified)
                    gdf_simplified.to_file(str(output_file), driver='GeoJSON')

                    print(f"   ✓ Simplified {len(gdf_simplified):,} features")

                    # Recompress
                    gz_file.unlink()  # Remove old .gz
                    print(f"   Recompressing...")
                    subprocess.run(["gzip", "-k", str(output_file)], check=True, capture_output=True)
                    new_gz_size = gz_file.stat().st_size / (1024**2)
                    print(f"   ✓ Recompressed: {gz_file.name} ({new_gz_size:.1f} MB)")

                # Remove uncompressed version
                output_file.unlink()
                print(f"   ✓ Removed uncompressed version")
            except Exception as e:
                print(f"   ⚠️ Compression failed: {e}")
                print(f"   ✓ Keeping uncompressed: {output_file.name}")

        return True

    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def git_commit_and_push(plotting_tool_path, county_name):
    """Commit and push parcel boundaries to git"""
    print(f"\n📤 Committing and pushing to git...")

    try:
        os.chdir(plotting_tool_path)

        # Stage parcel files only
        data_dir = Path("static/data")
        county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()

        # Find parcel files for this county
        parcel_files = list(data_dir.glob(f"{county_clean}_parcels*"))

        if not parcel_files:
            print(f"   ⚠️ No parcel files found to stage")
            return False

        print(f"   Staging {len(parcel_files)} file(s)...")
        for f in parcel_files:
            print(f"   • {f.name}")
            subprocess.run(["git", "add", str(f)], check=True, capture_output=True)

        # Create commit message
        county_display = county_name.replace("_COUNTY", "").replace(" COUNTY", "").title()
        commit_msg = f"feat: add {county_display} County parcel boundaries layer"

        print(f"   Committing...")
        subprocess.run(["git", "commit", "-m", commit_msg], check=True, capture_output=True)

        print(f"   Pushing to origin/master...")
        subprocess.run(["git", "push", "origin", "master"], check=True, capture_output=True)

        print(f"   ✓ Committed and pushed to master")
        return True

    except subprocess.CalledProcessError as e:
        print(f"   ⚠️ Git error: {e}")
        return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 run.py '[COUNTY_NAME]'")
        print("Example: python3 run.py 'DURHAM COUNTY'")
        sys.exit(1)

    county_name = sys.argv[1].strip()

    print(f"📦 Uploading {county_name} parcel boundaries to PlottingTool...")
    print(f"=" * 80)

    # Define paths
    plotting_tool_path = Path.home() / ".openclaw/workspace/projects/PlottingTool"
    plotting_tool_data_dir = plotting_tool_path / "static/data"

    if not plotting_tool_data_dir.exists():
        print(f"❌ PlottingTool data directory not found: {plotting_tool_data_dir}")
        sys.exit(1)

    # Upload parcel boundaries
    success_upload = upload_parcel_boundaries(county_name, plotting_tool_data_dir)

    # Git commit and push
    success_git = False
    if success_upload:
        success_git = git_commit_and_push(plotting_tool_path, county_name)

    # Summary
    print(f"\n" + "=" * 80)
    print(f"📊 Upload Summary:")
    print(f"=" * 80)
    print(f"{'✅' if success_upload else '❌'} Parcel Boundaries Upload")
    print(f"{'✅' if success_git else '❌'} Git Push")

    if success_upload and success_git:
        print(f"\n✅ Parcel boundaries uploaded and pushed to master!")
        sys.exit(0)
    else:
        print(f"\n❌ Upload failed, check details above")
        sys.exit(1)


if __name__ == "__main__":
    main()
