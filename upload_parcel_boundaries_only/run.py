#!/usr/bin/env python3
"""
Upload Only Parcel Boundaries to PlottingTool (PMTiles)

Converts the parcel shapefile straight to a PMTiles vector tileset and pushes
to git. The plotting tool serves parcel boundaries as PMTiles (vector tiles),
NOT GeoJSON, so this produces `{county}_parcels.pmtiles`.

Usage:
    python3 run.py "[COUNTY_NAME]"

Example:
    python3 run.py "DURHAM COUNTY"

Output:
    - Writes {county}_parcels.pmtiles to PlottingTool/static/data/
    - Commits and pushes to git master

Requirements:
    - pyogrio with the PMTiles driver (GDAL >= 3.8 built with PMTiles support)
    - geopandas
"""

import sys
import os
import subprocess
from pathlib import Path

try:
    import geopandas as gpd
    import pyogrio
except ImportError:
    print("❌ geopandas + pyogrio (with PMTiles driver) required. "
          "Install with: pip install 'pyogrio>=0.8' geopandas")
    sys.exit(1)


# --- Shared PMTiles format (matches every layer already in the plotting tool) --
#   * reprojected to EPSG:4326
#   * only the fields the map actually needs (parcels = geometry only)
#   * gzip-compressed tiles + per-zoom simplification (lossless at display res)
#   * minzoom 6; maxzoom 15 for parcels (other layers use 14)
def write_pmtiles(gdf, out_path, layer, keep_fields, maxzoom=14):
    """Write a GeoDataFrame as a drop-in plotting-tool PMTiles layer.
    Returns the number of features written (0 if nothing valid)."""
    if gdf.crs is not None and gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs(4326)
    gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty]
    if len(gdf) == 0:
        return 0
    gname = gdf.geometry.name
    cols = [c for c in keep_fields if c in gdf.columns] + [gname]
    gdf = gdf[cols].copy()

    tmp = str(out_path) + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    pyogrio.write_dataframe(
        gdf, tmp, driver="PMTiles", layer=layer,
        dataset_options={"MINZOOM": "6", "MAXZOOM": str(maxzoom), "SIMPLIFICATION": "4"},
    )
    os.replace(tmp, str(out_path))
    return len(gdf)


def get_county_folder(county_name):
    """Get county folder path"""
    county_folder_name = county_name.upper().replace(' ', '_')
    if not county_folder_name.endswith('_COUNTY'):
        county_folder_name += '_COUNTY'
    return Path.home() / "Desktop" / county_folder_name


def upload_parcel_boundaries(county_name, plotting_tool_data_dir):
    """Convert the parcel shapefile to a PMTiles vector tileset."""
    print(f"📦 Building Parcel Boundaries PMTiles...")

    county_folder = get_county_folder(county_name)
    county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()
    county_part = county_name.split()[0].lower()

    shapefiles_dir = county_folder / "County Shapefiles"
    shapefile = shapefiles_dir / f"nc_{county_part}_parcels_poly.shp"

    if not shapefile.exists():
        print(f"   ❌ Parcel shapefile not found: {shapefile}")
        return False

    try:
        print(f"   Reading shapefile: {shapefile.name}")
        gdf = gpd.read_file(str(shapefile))

        output_file = plotting_tool_data_dir / f"{county_clean}_parcels.pmtiles"
        print(f"   Writing PMTiles (layer='parcels', z6-15, geometry only)...")
        n = write_pmtiles(gdf, output_file, layer="parcels", keep_fields=[], maxzoom=15)
        if n == 0:
            print(f"   ❌ No valid geometry to write")
            return False

        size_mb = output_file.stat().st_size / (1024**2)
        print(f"   ✓ Created: {output_file.name} ({n:,} features, {size_mb:.1f} MB)")
        return True

    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def git_commit_and_push(plotting_tool_path, county_name):
    """Commit and push the parcel PMTiles to git master."""
    print(f"\n📤 Committing and pushing to git...")

    try:
        os.chdir(plotting_tool_path)

        data_dir = Path("static/data")
        county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()

        parcel_files = list(data_dir.glob(f"{county_clean}_parcels.pmtiles"))
        if not parcel_files:
            print(f"   ⚠️ No parcel PMTiles found to stage")
            return False

        print(f"   Staging {len(parcel_files)} file(s)...")
        for f in parcel_files:
            print(f"   • {f.name}")
            subprocess.run(["git", "add", str(f)], check=True, capture_output=True)

        county_display = county_name.replace("_COUNTY", "").replace(" COUNTY", "").title()
        commit_msg = f"feat: add {county_display} County parcel boundaries layer (pmtiles)"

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

    print(f"📦 Uploading {county_name} parcel boundaries (PMTiles) to PlottingTool...")
    print(f"=" * 80)

    plotting_tool_path = Path.home() / ".openclaw/workspace/projects/PlottingTool"
    plotting_tool_data_dir = plotting_tool_path / "static/data"

    if not plotting_tool_data_dir.exists():
        print(f"❌ PlottingTool data directory not found: {plotting_tool_data_dir}")
        sys.exit(1)

    success_upload = upload_parcel_boundaries(county_name, plotting_tool_data_dir)

    success_git = False
    if success_upload:
        success_git = git_commit_and_push(plotting_tool_path, county_name)

    print(f"\n" + "=" * 80)
    print(f"📊 Upload Summary:")
    print(f"=" * 80)
    print(f"{'✅' if success_upload else '❌'} Parcel Boundaries PMTiles")
    print(f"{'✅' if success_git else '❌'} Git Push")

    if success_upload and success_git:
        print(f"\n✅ Parcel boundaries uploaded and pushed to master!")
        sys.exit(0)
    else:
        print(f"\n❌ Upload failed, check details above")
        sys.exit(1)


if __name__ == "__main__":
    main()
