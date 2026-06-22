#!/usr/bin/env python3
"""
Skill 12: Upload County Data to PlottingTool (PMTiles)

Converts a county's GIS layers straight to PMTiles vector tilesets and pushes
them to master. The plotting tool serves every map layer as PMTiles (vector
tiles), NOT GeoJSON, so each layer is written in the exact drop-in format the
app expects:

    layer            file                              mvt layer     fields        maxzoom
    ---------------- --------------------------------- ------------- ------------- -------
    parcels          {c}_parcels.pmtiles               parcels       (geometry)    15
    wetlands         {c}_wetlands.pmtiles              wetlands      (geometry)    14
    soil             {c}_soil.pmtiles                  soil          MUSYM         14
    FEMA areas       {c}_v_e_fld_haz_ar.pmtiles        fema_area     ZONE_LID_V,SFHA_TF  14
    FEMA lines       {c}_v_e_fld_haz_ln.pmtiles        fema_lines    (geometry)    14
    contours         {c}_contours.pmtiles              contours      elevation     14

All tiles are EPSG:4326, gzip-compressed, with per-zoom simplification
(lossless at display resolution). County boundaries and sewer are NOT produced
here: the app draws county outlines from the single state-wide layer, and
sewer is served from the database, not as a map tile.

Usage:
    python3 run.py "[COUNTY_NAME]"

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


# ---------------------------------------------------------------------------
# Shared PMTiles writer — the single source of truth for the tile format.
# ---------------------------------------------------------------------------
def write_pmtiles(gdf, out_path, layer, keep_fields, maxzoom=14):
    """Write a GeoDataFrame as a drop-in plotting-tool PMTiles layer.

    * reproject to EPSG:4326
    * drop null/empty geometry
    * keep only `keep_fields` (+ geometry)
    * gzip tiles + per-zoom SIMPLIFICATION=4 (sub-pixel, lossless on screen)
    * minzoom 6, maxzoom `maxzoom`

    Returns the number of features written (0 if nothing valid).
    """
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
    """Get county folder path (uppercase, underscores, _COUNTY suffix)."""
    county_folder_name = county_name.upper().replace(' ', '_')
    if not county_folder_name.endswith('_COUNTY'):
        county_folder_name += '_COUNTY'
    return Path.home() / "Desktop" / county_folder_name


def county_slug(county_name):
    """File slug: lowercase, no spaces, no _COUNTY (e.g. 'newhanover')."""
    return county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()


def _layer_done(out_file, layer, n):
    size_mb = out_file.stat().st_size / (1024**2)
    print(f"   ✓ {out_file.name} (layer '{layer}', {n:,} features, {size_mb:.1f} MB)")


# ---------------------------------------------------------------------------
# Per-layer builders
# ---------------------------------------------------------------------------
def upload_wetlands(county_name, data_dir):
    print("🌿 Wetlands...")
    folder = get_county_folder(county_name)
    slug = county_slug(county_name)
    part = county_name.split()[0].lower()
    shp = folder / "County Wetlands" / f"{part}_county_wetlands.shp"
    if not shp.exists():
        print(f"   ⚠️ Wetlands shapefile not found: {shp}")
        return False
    try:
        gdf = gpd.read_file(str(shp))
        out = data_dir / f"{slug}_wetlands.pmtiles"
        n = write_pmtiles(gdf, out, layer="wetlands", keep_fields=[], maxzoom=14)
        if n == 0:
            print("   ⚠️ No valid wetlands geometry")
            return False
        _layer_done(out, "wetlands", n)
        return True
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False


def _find_shp(root, stem):
    for shp in root.glob("**/*.shp"):
        if shp.stem.lower() == stem:
            return shp
    return None


def upload_fema_layers(county_name, data_dir):
    print("🌊 FEMA Flood...")
    folder = get_county_folder(county_name)
    slug = county_slug(county_name)
    fema_dir = folder / "FEMA"
    if not fema_dir.exists():
        print(f"   ⚠️ FEMA folder not found: {fema_dir}")
        return False

    jobs = [
        ("v_e_fld_haz_ar", "fema_area",  ["ZONE_LID_V", "SFHA_TF"]),
        ("v_e_fld_haz_ln", "fema_lines", []),
    ]
    any_ok = False
    for stem, layer, keep in jobs:
        shp = _find_shp(fema_dir, stem)
        if not shp:
            print(f"   ⊘ {stem}.shp not found, skipping")
            continue
        try:
            gdf = gpd.read_file(str(shp))
            if "ZONE_LID_VALUE" in gdf.columns and "ZONE_LID_V" not in gdf.columns:
                gdf = gdf.rename(columns={"ZONE_LID_VALUE": "ZONE_LID_V"})
            out = data_dir / f"{slug}_{stem}.pmtiles"
            n = write_pmtiles(gdf, out, layer=layer, keep_fields=keep, maxzoom=14)
            if n == 0:
                print(f"   ⊘ {out.name}: no features")
                continue
            _layer_done(out, layer, n)
            any_ok = True
        except Exception as e:
            print(f"   ❌ Error on {shp.name}: {e}")
    return any_ok


def upload_soil_data(county_name, data_dir):
    print("🌱 Soil...")
    folder = get_county_folder(county_name)
    slug = county_slug(county_name)
    soil_dir = folder / "County Soil"
    if not soil_dir.exists():
        print(f"   ⚠️ Soil folder not found: {soil_dir}")
        return False

    # SSURGO soil map-unit polygons carry the MUSYM code the map colours by.
    candidates = []
    for pat in ["soilmu_a_*.shp", "soilmu*a*.shp", "*_s_pol_ar.shp", "*mupolygon*.shp", "*.shp"]:
        candidates += list(soil_dir.glob("**/" + pat))
    seen = set()
    for shp in candidates:
        if shp in seen:
            continue
        seen.add(shp)
        try:
            info = pyogrio.read_info(str(shp))
            if "MUSYM" not in info["fields"]:
                continue
            gdf = gpd.read_file(str(shp))
            out = data_dir / f"{slug}_soil.pmtiles"
            n = write_pmtiles(gdf, out, layer="soil", keep_fields=["MUSYM"], maxzoom=14)
            if n == 0:
                continue
            _layer_done(out, "soil", n)
            return True
        except Exception as e:
            print(f"   ⚠️ {shp.name}: {e}")
    print("   ⚠️ No SSURGO soil shapefile with MUSYM found")
    return False


def upload_parcel_boundaries(county_name, data_dir):
    print("📦 Parcel Boundaries...")
    folder = get_county_folder(county_name)
    slug = county_slug(county_name)
    part = county_name.split()[0].lower()
    shp = folder / "County Shapefiles" / f"nc_{part}_parcels_poly.shp"
    if not shp.exists():
        print(f"   ⚠️ Parcel shapefile not found: {shp}")
        return False
    try:
        gdf = gpd.read_file(str(shp))
        out = data_dir / f"{slug}_parcels.pmtiles"
        n = write_pmtiles(gdf, out, layer="parcels", keep_fields=[], maxzoom=15)
        if n == 0:
            print("   ⚠️ No valid parcel geometry")
            return False
        _layer_done(out, "parcels", n)
        return True
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False


# Common contour-elevation field names -> normalize to 'elevation' (what the
# map's contour labels read).
_ELEV_FIELDS = ["elevation", "Elevation", "ELEV", "Elev", "CONTOUR", "Contour",
                "ContourEle", "CONTOURELE", "ELEVATION"]


def upload_contours(county_name, data_dir):
    print("⛰️ Contours...")
    folder = get_county_folder(county_name)
    slug = county_slug(county_name)
    part = county_name.split()[0].lower()
    cdir = folder / "County Contours"
    shp = cdir / f"{part.upper()}_5ft_Contours.shp"
    if not shp.exists():
        # tolerate other naming
        cands = list(cdir.glob("*ontour*.shp")) if cdir.exists() else []
        if not cands:
            print(f"   ⚠️ Contours shapefile not found in {cdir}")
            return False
        shp = cands[0]
    try:
        gdf = gpd.read_file(str(shp))
        elev = next((f for f in _ELEV_FIELDS if f in gdf.columns), None)
        keep = []
        if elev:
            if elev != "elevation":
                gdf = gdf.rename(columns={elev: "elevation"})
            keep = ["elevation"]
        else:
            print("   ⚠️ No elevation field found; writing geometry-only contours")
        out = data_dir / f"{slug}_contours.pmtiles"
        n = write_pmtiles(gdf, out, layer="contours", keep_fields=keep, maxzoom=14)
        if n == 0:
            print("   ⚠️ No valid contour geometry")
            return False
        _layer_done(out, "contours", n)
        return True
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False


def git_commit_and_push(plotting_tool_path, county_name):
    print("\n📤 Committing and pushing to git...")
    try:
        os.chdir(plotting_tool_path)
        slug = county_slug(county_name)
        files = sorted(Path("static/data").glob(f"{slug}_*.pmtiles"))
        if not files:
            print("   ⚠️ No PMTiles produced to stage")
            return False
        print(f"   Staging {len(files)} PMTiles...")
        for f in files:
            print(f"   • {f.name} ({f.stat().st_size/1024**2:.1f} MB)")
            subprocess.run(["git", "add", str(f)], check=True, capture_output=True)

        county_display = county_name.replace("_COUNTY", "").replace(" COUNTY", "").title()
        commit_msg = f"feat: {county_display} County map layers uploaded (pmtiles)"
        subprocess.run(["git", "commit", "-m", commit_msg], check=True, capture_output=True)
        subprocess.run(["git", "push", "origin", "master"], check=True, capture_output=True)
        print("   ✓ Committed and pushed to master")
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
        print("Example: python3 run.py 'ALEXANDER COUNTY'")
        sys.exit(1)

    county_name = sys.argv[1].strip()
    print(f"📤 Uploading {county_name} map layers (PMTiles) to PlottingTool...")
    print("=" * 80)

    plotting_tool_path = Path.home() / ".openclaw/workspace/projects/PlottingTool"
    data_dir = plotting_tool_path / "static/data"
    if not data_dir.exists():
        print(f"❌ PlottingTool data directory not found: {data_dir}")
        sys.exit(1)

    results = {
        "Parcel Boundaries": upload_parcel_boundaries(county_name, data_dir),
        "Wetlands": upload_wetlands(county_name, data_dir),
        "Soil": upload_soil_data(county_name, data_dir),
        "FEMA Flood": upload_fema_layers(county_name, data_dir),
        "Contours": upload_contours(county_name, data_dir),
    }
    results["Git Push"] = git_commit_and_push(plotting_tool_path, county_name)

    print("\n" + "=" * 80)
    print("📊 Upload Summary:")
    print("=" * 80)
    for layer, ok in results.items():
        print(f"{'✅' if ok else '⚠️'} {layer}")

    # Success if at least one layer built and the push went through.
    built = any(v for k, v in results.items() if k != "Git Push")
    if built and results["Git Push"]:
        print("\n✅ Layers uploaded and pushed to master!")
        sys.exit(0)
    else:
        print("\n⚠️ Some layers failed — check details above")
        sys.exit(1)


if __name__ == "__main__":
    main()
