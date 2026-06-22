#!/usr/bin/env python3
"""
Skill: Upload FEMA Flood Data to PlottingTool (PMTiles)

Converts the two FEMA flood-hazard shapefiles the plotting tool actually uses
(V_E_FLD_HAZ_AR = areas, V_E_FLD_HAZ_LN = lines) into PMTiles vector tilesets
and pushes them to master. All the other shapefiles in the FEMA download
(hydraulics, cross-sections, panels, etc.) are ignored.

Usage:
    python3 run.py "[COUNTY_NAME]"

Example:
    python3 run.py "BRUNSWICK COUNTY"

Output:
    - {county}_v_e_fld_haz_ar.pmtiles  (layer 'fema_area', fields ZONE_LID_V + SFHA_TF)
    - {county}_v_e_fld_haz_ln.pmtiles  (layer 'fema_lines', geometry only)
    - Commits and pushes to master

Requirements:
    - pyogrio with the PMTiles driver (GDAL >= 3.8) + geopandas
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


def write_pmtiles(gdf, out_path, layer, keep_fields, maxzoom=14):
    """Write a GeoDataFrame as a drop-in plotting-tool PMTiles layer (z6-14,
    EPSG:4326, gzip + per-zoom simplification). Returns feature count."""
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


def _find_shp(fema_dir, stem):
    """Find a shapefile by stem (case-insensitive) anywhere under the FEMA dir."""
    for shp in fema_dir.glob("**/*.shp"):
        if shp.stem.lower() == stem:
            return shp
    return None


def upload_fema_layers(county_name, plotting_tool_data_dir):
    """Build fema_area + fema_lines PMTiles from the NC effective flood data."""
    print(f"🌊 Building FEMA Flood PMTiles...")

    county_folder = get_county_folder(county_name)
    county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()

    fema_dir = county_folder / "FEMA"
    if not fema_dir.exists():
        print(f"   ❌ FEMA folder not found: {fema_dir}")
        return False

    # The plotting tool only consumes these two layers.
    #   AR -> fill polygons coloured by ZONE_LID_V / SFHA_TF
    #   LN -> outline lines (geometry only)
    jobs = [
        ("v_e_fld_haz_ar", "fema_area",  ["ZONE_LID_V", "SFHA_TF"]),
        ("v_e_fld_haz_ln", "fema_lines", []),
    ]

    converted_files = []
    for stem, layer, keep in jobs:
        shp = _find_shp(fema_dir, stem)
        if not shp:
            print(f"   ⊘ {stem}.shp not found, skipping")
            continue
        try:
            gdf = gpd.read_file(str(shp))
            # ZONE_LID_VALUE is the full field name; shapefiles truncate it to
            # ZONE_LID_V (10-char DBF limit). Support both so colouring works.
            if "ZONE_LID_VALUE" in gdf.columns and "ZONE_LID_V" not in gdf.columns:
                gdf = gdf.rename(columns={"ZONE_LID_VALUE": "ZONE_LID_V"})
            out = plotting_tool_data_dir / f"{county_clean}_{stem}.pmtiles"
            n = write_pmtiles(gdf, out, layer=layer, keep_fields=keep, maxzoom=14)
            if n == 0:
                print(f"   ⊘ {out.name}: no valid features, skipped")
                continue
            size_mb = out.stat().st_size / (1024**2)
            print(f"   ✓ {out.name} (layer '{layer}', {n:,} features, {size_mb:.1f} MB)")
            converted_files.append(out)
        except Exception as e:
            print(f"   ❌ Error converting {shp.name}: {e}")
            import traceback
            traceback.print_exc()

    if not converted_files:
        print(f"   ❌ No FEMA layers were converted")
        return False
    print(f"   ✅ Built {len(converted_files)} FEMA PMTiles layers")
    return True, converted_files


def git_commit_and_push_fema(plotting_tool_path, county_name, converted_files):
    """Commit and push FEMA PMTiles to git master."""
    print(f"\n📤 Committing and pushing FEMA PMTiles to master...")

    try:
        os.chdir(plotting_tool_path)

        print(f"   Staging {len(converted_files)} FEMA PMTiles...")
        for f in converted_files:
            subprocess.run(["git", "add", str(f)], check=True, capture_output=True)
            print(f"   ✓ Staged {f.name}")

        county_display = county_name.replace("_COUNTY", "").replace(" COUNTY", "").title()
        commit_msg = f"feat: {county_display} County FEMA flood data uploaded (pmtiles)"

        print(f"   Committing: '{commit_msg}'")
        subprocess.run(["git", "commit", "-m", commit_msg], check=True, capture_output=True)
        print(f"   Pushing to origin/master...")
        subprocess.run(["git", "push", "origin", "master"], check=True, capture_output=True)

        print(f"   ✅ FEMA PMTiles committed and pushed to master")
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

    print(f"📤 Uploading {county_name} FEMA data (PMTiles) to PlottingTool...")
    print(f"=" * 80)

    plotting_tool_path = Path.home() / ".openclaw/workspace/projects/PlottingTool"
    plotting_tool_data_dir = plotting_tool_path / "static" / "data"

    if not plotting_tool_data_dir.exists():
        print(f"❌ PlottingTool data directory not found: {plotting_tool_data_dir}")
        sys.exit(1)

    result = upload_fema_layers(county_name, plotting_tool_data_dir)
    if not result or result is False:
        print(f"❌ Failed to convert FEMA layers")
        sys.exit(1)

    success, converted_files = result
    if not success or not converted_files:
        print(f"❌ No FEMA files to upload")
        sys.exit(1)

    if git_commit_and_push_fema(plotting_tool_path, county_name, converted_files):
        print(f"\n✅ SUCCESS: {county_name} FEMA data uploaded to PlottingTool")
    else:
        print(f"\n❌ FAILED: Could not commit/push FEMA data")
        sys.exit(1)


if __name__ == "__main__":
    main()
