#!/usr/bin/env python3
"""
Skill 12: Upload County Data to PlottingTool

Converts all county GIS data (shapefiles, GeoJSON) to standardized GeoJSON format
and uploads to PlottingTool static/data folder. Updates git and pushes to main/master.

Usage:
    python3 run.py "[COUNTY_NAME]"

Example:
    python3 run.py "ALEXANDER COUNTY"

Output:
    - Uploads GeoJSON layers to /home/artie/.openclaw/workspace/projects/PlottingTool/static/data/
    - Commits and pushes to git main/master
"""

import sys
import os
import json
import glob
import shutil
import subprocess
from pathlib import Path
from datetime import datetime

try:
    import geopandas as gpd
except ImportError:
    print("❌ geopandas required. Install with: pip install geopandas")
    sys.exit(1)


def get_county_folder(county_name):
    """Get county folder path (uses underscores, not spaces, with _COUNTY suffix)"""
    county_folder_name = county_name.upper().replace(' ', '_')
    if not county_folder_name.endswith('_COUNTY'):
        county_folder_name += '_COUNTY'
    return Path.home() / "Desktop" / county_folder_name


def convert_shapefile_to_geojson(shapefile_path, output_path):
    """Convert shapefile to GeoJSON"""
    try:
        gdf = gpd.read_file(shapefile_path)

        # Ensure WGS84
        if gdf.crs and gdf.crs.to_epsg() != 4326:
            gdf = gdf.to_crs(epsg=4326)

        gdf.to_file(output_path, driver='GeoJSON')
        return True
    except Exception as e:
        print(f"   ⚠️ Error converting {shapefile_path}: {e}")
        return False


def upload_county_boundaries(county_name, plotting_tool_data_dir):
    """Upload county boundaries layer"""
    print(f"📍 Uploading County Boundaries...")

    county_folder = get_county_folder(county_name)
    # Handle both "ALAMANCE COUNTY" (space) and "ALAMANCE_COUNTY" (underscore) naming
    county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()
    county_part = county_name.split()[0].lower()  # Get just first word for filenames

    boundaries_dir = county_folder / "County Boundaries"
    shapefile = boundaries_dir / f"{county_part}_county_boundary.shp"

    if not shapefile.exists():
        print(f"   ⚠️ Boundaries shapefile not found: {shapefile}")
        return False

    output_file = plotting_tool_data_dir / f"{county_clean}_boundaries.geojson"

    if convert_shapefile_to_geojson(str(shapefile), str(output_file)):
        print(f"   ✓ Saved: {output_file.name}")
        return True
    return False


def upload_wetlands(county_name, plotting_tool_data_dir):
    """Upload wetlands layer"""
    print(f"🌿 Uploading Wetlands...")

    county_folder = get_county_folder(county_name)
    # Handle both "ALAMANCE COUNTY" (space) and "ALAMANCE_COUNTY" (underscore) naming
    county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()
    county_part = county_name.split()[0].lower()  # Get just first word for filenames

    wetlands_dir = county_folder / "County Wetlands"
    shapefile = wetlands_dir / f"{county_part}_county_wetlands.shp"

    if not shapefile.exists():
        print(f"   ⚠️ Wetlands shapefile not found: {shapefile}")
        return False

    output_file = plotting_tool_data_dir / f"{county_clean}_wetlands.geojson"

    if convert_shapefile_to_geojson(str(shapefile), str(output_file)):
        print(f"   ✓ Saved: {output_file.name}")
        return True
    return False


def upload_fema_layers(county_name, plotting_tool_data_dir):
    """Upload individual FEMA flood data shapefiles as separate GeoJSON files (like Lee County)"""
    print(f"🌊 Uploading FEMA Flood Data...")

    county_folder = get_county_folder(county_name)
    # Handle both "ALAMANCE COUNTY" (space) and "ALAMANCE_COUNTY" (underscore) naming
    county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()

    fema_dir = county_folder / "FEMA"

    if not fema_dir.exists():
        print(f"   ⚠️ FEMA folder not found: {fema_dir}")
        return False

    # Find all shapefiles in FEMA directory
    shapefiles = list(fema_dir.glob("**/*.shp"))

    if not shapefiles:
        print(f"   ⚠️ No shapefiles found in FEMA folder")
        return False

    print(f"   Found {len(shapefiles)} FEMA shapefiles, converting individually...")

    success_count = 0

    for shapefile in shapefiles:
        try:
            gdf = gpd.read_file(str(shapefile))

            # Skip empty shapefiles (no features)
            if len(gdf) == 0:
                print(f"   ⊘ {shapefile.name}: empty (0 features, skipped)")
                continue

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

            # Compress if file is over 50MB (to keep under 100MB when compressed)
            file_size_mb = output_file.stat().st_size / (1024**2)
            if file_size_mb > 50:
                try:
                    import subprocess
                    subprocess.run(["gzip", "-k", str(output_file)], check=True, capture_output=True)
                    gz_file = output_file.with_suffix('.geojson.gz')
                    gz_size = gz_file.stat().st_size / (1024**2)
                    print(f"   ✓ {gz_file.name} ({len(gdf)} features, {gz_size:.1f} MB compressed)")
                    # Remove uncompressed version
                    output_file.unlink()
                except Exception as e:
                    print(f"   ⚠️ Compression failed: {e}")
            else:
                print(f"   ✓ {output_file.name} ({len(gdf)} features, {file_size_mb:.1f} MB)")

            success_count += 1

        except Exception as e:
            print(f"   ⚠️ Error processing {shapefile.name}: {e}")
            continue

    return success_count > 0


def upload_soil_data(county_name, plotting_tool_data_dir):
    """Upload soil data layers - prioritizes SSURGO polygon shapefiles"""
    print(f"🌱 Uploading Soil Data...")

    county_folder = get_county_folder(county_name)
    # Handle both "ALAMANCE COUNTY" (space) and "ALAMANCE_COUNTY" (underscore) naming
    county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()

    soil_dir = county_folder / "County Soil"

    if not soil_dir.exists():
        print(f"   ⚠️ Soil folder not found: {soil_dir}")
        return False

    output_file = plotting_tool_data_dir / f"{county_clean}_soil.geojson"

    # Priority 1: Look for SSURGO soil polygon shapefiles (*_s_pol_ar.shp or *_s_pol.shp)
    ssurgo_patterns = ["*_s_pol_ar.shp", "*_s_pol.shp"]
    for pattern in ssurgo_patterns:
        shapefiles = list(soil_dir.glob(pattern))
        if shapefiles:
            soil_shp = shapefiles[0]
            if convert_shapefile_to_geojson(str(soil_shp), str(output_file)):
                # Validate that the output has features
                try:
                    with open(output_file) as f:
                        data = json.load(f)
                        feature_count = len(data.get('features', []))
                        if feature_count > 0:
                            print(f"   ✓ Saved: {output_file.name} ({feature_count:,} features)")
                            return True
                        else:
                            print(f"   ⚠️ Converted file has no features, removing")
                            output_file.unlink()
                except Exception as e:
                    print(f"   ⚠️ Error validating output: {e}")
                    if output_file.exists():
                        output_file.unlink()

    # Priority 2: Look for non-empty GeoJSON files
    geojson_files = list(soil_dir.glob("*.geojson"))
    for soil_file in geojson_files:
        try:
            with open(soil_file) as f:
                data = json.load(f)
                feature_count = len(data.get('features', []))
                if feature_count > 0:
                    shutil.copy(str(soil_file), str(output_file))
                    print(f"   ✓ Saved: {output_file.name} ({feature_count:,} features)")
                    return True
        except Exception as e:
            print(f"   ⚠️ Skipping {soil_file.name}: {e}")
            continue

    # Priority 3: Convert SSURGO mupolygon shapefiles (soilmu_*_nc*.shp) - only if they have MUSYM
    mupolygon_patterns = ["soilmu*_a*.shp", "*mupolygon*.shp"]
    for pattern in mupolygon_patterns:
        shapefiles = list(soil_dir.glob(pattern))
        for soil_shp in shapefiles:
            if convert_shapefile_to_geojson(str(soil_shp), str(output_file)):
                # Check if output has MUSYM attribute (required for proper styling)
                try:
                    with open(output_file) as f:
                        data = json.load(f)
                        features = data.get('features', [])
                        feature_count = len(features)

                        # Check first feature for MUSYM attribute
                        has_musym = False
                        if features and 'properties' in features[0]:
                            has_musym = 'MUSYM' in features[0]['properties']

                        if feature_count > 0 and has_musym:
                            print(f"   ✓ Saved: {output_file.name} ({feature_count:,} features with MUSYM)")
                            return True
                        else:
                            print(f"   ⚠️ {soil_shp.name}: {feature_count} features but no MUSYM attribute (incomplete SSURGO data)")
                            output_file.unlink()
                except Exception as e:
                    print(f"   ⚠️ Error validating {soil_shp.name}: {e}")
                    if output_file.exists():
                        output_file.unlink()
                    continue

    print(f"   ⚠️ No SSURGO soil data with MUSYM classification found in {soil_dir}")
    print(f"      (Requires complete soilmu_*_nc*.shp files with MUSYM attribute)")
    return False


def document_soil_colors(county_name, plotting_tool_data_dir):
    """Document MUSYM color palette for reference (supports dynamic mapping in map)."""
    try:
        county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()
        soil_file = plotting_tool_data_dir / f"{county_clean}_soil.geojson"

        if not soil_file.exists():
            return False

        # Color palette for MUSYM codes (based on first letter)
        color_palette = {
            'A': '#A0826D', 'B': '#8B6F47', 'C': '#CD853F', 'D': '#D2B48C', 'E': '#DAA520',
            'F': '#F4A460', 'G': '#CD9B1D', 'H': '#5F9EA0', 'I': '#FFB6C1', 'L': '#D2B48C',
            'M': '#B8860B', 'N': '#8B8B83', 'P': '#9370DB', 'R': '#A0522D', 'S': '#D3D3D3',
            'T': '#DEB887', 'U': '#C9A961', 'V': '#DAA520', 'W': '#87CEEB', 'Y': '#F0E68C'
        }

        # Read unique MUSYM codes from soil data
        with open(soil_file) as f:
            data = json.load(f)
            musym_codes = set()
            for feature in data.get('features', []):
                musym = feature.get('properties', {}).get('MUSYM')
                if musym:
                    musym_codes.add(musym)

        if not musym_codes:
            return False

        # Create reference document
        ref_file = plotting_tool_data_dir / f"{county_clean}_soil_colors.json"
        soil_colors = {}
        for musym in sorted(musym_codes):
            soil_colors[musym] = color_palette.get(musym[0], '#D2B48C')

        with open(ref_file, 'w') as f:
            json.dump({
                'county': county_name,
                'musym_color_map': soil_colors,
                'note': 'Colors generated dynamically by first letter of MUSYM code',
                'palette': color_palette
            }, f, indent=2)

        return True
    except Exception as e:
        return False


def upload_parcel_boundaries(county_name, plotting_tool_data_dir):
    """Upload parcel boundaries layer"""
    print(f"📦 Uploading Parcel Boundaries...")

    county_folder = get_county_folder(county_name)
    # Handle both "ALAMANCE COUNTY" (space) and "ALAMANCE_COUNTY" (underscore) naming
    county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()
    county_part = county_name.split()[0].lower()  # Get just first word for filenames

    shapefiles_dir = county_folder / "County Shapefiles"
    shapefile = shapefiles_dir / f"nc_{county_part}_parcels_poly.shp"

    if not shapefile.exists():
        print(f"   ⚠️ Parcel shapefile not found: {shapefile}")
        return False

    output_file = plotting_tool_data_dir / f"{county_clean}_parcels.geojson"

    if convert_shapefile_to_geojson(str(shapefile), str(output_file)):
        # Compress if file is over 50MB (to keep under 100MB when compressed)
        file_size_mb = output_file.stat().st_size / (1024**2)
        if file_size_mb > 50:
            try:
                import subprocess
                subprocess.run(["gzip", "-k", str(output_file)], check=True, capture_output=True)
                gz_file = output_file.with_suffix('.geojson.gz')
                gz_size = gz_file.stat().st_size / (1024**2)
                print(f"   ✓ {gz_file.name} ({gz_size:.1f} MB compressed)")
                # Remove uncompressed version
                output_file.unlink()
            except Exception as e:
                print(f"   ⚠️ Compression failed: {e}")
                print(f"   ✓ Saved uncompressed: {output_file.name}")
        else:
            print(f"   ✓ Saved: {output_file.name}")
        return True
    return False


def upload_sewer_data(county_name, plotting_tool_data_dir):
    """Upload sewer lines and manholes layer"""
    print(f"🚰 Uploading Sewer Data...")

    county_folder = get_county_folder(county_name)
    # Handle both "ALAMANCE COUNTY" (space) and "ALAMANCE_COUNTY" (underscore) naming
    county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()

    sewer_dir = county_folder / "Sewer Lines and Manholes"

    if not sewer_dir.exists():
        print(f"   ⚠️ Sewer folder not found, skipping")
        return True  # Not an error, just skip

    # Check if folder is empty
    files = list(sewer_dir.glob("*"))
    if not files:
        print(f"   ⚠️ Sewer folder is empty, skipping")
        return True

    # Look for shapefiles or GeoJSON
    shapefiles = list(sewer_dir.glob("*.shp"))
    geojson_files = list(sewer_dir.glob("*.geojson"))

    if geojson_files:
        # Copy GeoJSON
        sewer_file = geojson_files[0]
        output_file = plotting_tool_data_dir / f"{county_clean}_sewer.geojson"
        shutil.copy(str(sewer_file), str(output_file))
        print(f"   ✓ Saved: {output_file.name}")
        return True

    elif shapefiles:
        # Convert shapefile
        shapefile = shapefiles[0]
        output_file = plotting_tool_data_dir / f"{county_clean}_sewer.geojson"
        if convert_shapefile_to_geojson(str(shapefile), str(output_file)):
            print(f"   ✓ Saved: {output_file.name}")
            return True

    print(f"   ⚠️ No sewer data files found, skipping")
    return True


def upload_contours(county_name, plotting_tool_data_dir):
    """Upload contours/elevation layer - Skill 11 pre-simplifies shapefile, we convert & compress"""
    print(f"⛰️ Uploading Contours/Elevation...")

    county_folder = get_county_folder(county_name)
    county_clean = county_name.replace(" COUNTY", "").replace("_COUNTY", "").replace(" ", "").lower()
    county_folder_name = county_name.upper().replace(' ', '_')
    county_part = county_name.split()[0].lower()  # Get just first word for filenames

    contours_dir = county_folder / "County Contours"
    shapefile = contours_dir / f"{county_part.upper()}_5ft_Contours.shp"

    if not shapefile.exists():
        print(f"   ⚠️ Contours shapefile not found: {shapefile}")
        return False

    print(f"   ℹ️ Converting pre-simplified shapefile (from Skill 11) to GeoJSON...")

    # Convert to GeoJSON
    temp_file = plotting_tool_data_dir / f"{county_clean}_contours_temp.geojson"

    if not convert_shapefile_to_geojson(str(shapefile), str(temp_file)):
        return False

    # Compress contours as single file (apply 5x geometric simplification to reduce size)
    try:
        # Read to get feature count
        gdf = gpd.read_file(str(temp_file))
        total_features = len(gdf)

        # Apply 5x geometric simplification to reduce vertices (96.9% reduction typical)
        # Tolerance: 0.000225 degrees = 5x * 0.000045 degrees (5m at NC latitude)
        print(f"   Applying 5x geometric simplification to GeoJSON...")
        tolerance_degrees = 0.000225
        gdf['geometry'] = gdf.geometry.simplify(tolerance_degrees)
        gdf.to_file(str(temp_file), driver='GeoJSON')
        print(f"   ✓ Simplification complete")

        # Compress the GeoJSON file with gzip
        import subprocess
        import time
        result = subprocess.run(["gzip", "-9", str(temp_file)], check=True, capture_output=True)

        # Wait for gzip to complete and file to be written to disk
        gz_file = temp_file.with_suffix('.geojson.gz')
        max_wait = 30  # seconds
        waited = 0
        while not gz_file.exists() and waited < max_wait:
            time.sleep(0.5)
            waited += 0.5

        if not gz_file.exists():
            raise FileNotFoundError(f"Gzip compression failed, output file not found: {gz_file}")

        # Verify file has content
        gz_size = gz_file.stat().st_size
        if gz_size == 0:
            raise ValueError(f"Gzip file is empty: {gz_file}")

        # Move to final location
        output_file = plotting_tool_data_dir / f"{county_clean}_contours.geojson"
        final_file = output_file.with_suffix('.geojson.gz')
        import shutil
        shutil.move(str(gz_file), str(final_file))

        # Verify final file exists and has content
        if not final_file.exists():
            raise FileNotFoundError(f"Failed to move file to final location: {final_file}")

        final_size_mb = final_file.stat().st_size / (1024**2)

        print(f"   ✓ {final_file.name} ({total_features:,} contours, {final_size_mb:.1f} MB)")
        print(f"   (5ft contours, 5x downsampling + 5x geometric simplification, 5m tolerance)")

        return True

    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def git_commit_and_push(plotting_tool_path, county_name=None):
    """Commit and push changes to git main/master"""
    print(f"\n📤 Committing and pushing to git...")

    try:
        os.chdir(plotting_tool_path)

        # Add only compressed files and small files to avoid large file limits
        # Add compressed .gz/.bz2 files and geojson files under 100MB
        data_dir = Path("static/data")
        files_to_add = []

        for f in data_dir.glob("*"):
            if f.is_file():
                size_mb = f.stat().st_size / (1024**2)
                # Add .gz/.bz2 compressed files or small .geojson files (not uncompressed large ones)
                if f.suffix in [".gz", ".bz2"] or (f.suffix == ".geojson" and size_mb < 100):
                    files_to_add.append(str(f))

        if not files_to_add:
            print(f"   ⚠️ No files to add (all files too large)")
            return False

        # Verify files exist and have content before staging
        print(f"   Verifying {len(files_to_add)} files have content...")
        for f in files_to_add:
            fpath = Path(f)
            if not fpath.exists():
                raise FileNotFoundError(f"File missing: {f}")
            size = fpath.stat().st_size
            if size == 0:
                raise ValueError(f"File is empty: {f}")
            size_mb = size / (1024**2)
            print(f"   ✓ {fpath.name} ({size_mb:.1f} MB)")

        # Stage files
        print(f"   Staging files...")
        for f in files_to_add:
            subprocess.run(["git", "add", f], check=True, capture_output=True)

        # Commit with county-specific message
        if county_name:
            # Clean up county name for commit message
            county_display = county_name.replace("_COUNTY", "").replace(" COUNTY", "").title()
            commit_msg = f"feat: {county_display} County uploaded"
        else:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            commit_msg = f"feat: upload county data layers to plotting tool ({timestamp})"
        print(f"   Committing...")
        subprocess.run(["git", "commit", "-m", commit_msg], check=True, capture_output=True)

        # Push to main/master
        print(f"   Pushing to origin/master...")
        subprocess.run(["git", "push", "origin", "master"], check=True, capture_output=True)

        print(f"   ✓ Committed and pushed to main/master")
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

    print(f"📤 Uploading {county_name} data to PlottingTool...")
    print(f"=" * 80)

    # Define paths
    plotting_tool_path = Path.home() / ".openclaw/workspace/projects/PlottingTool"
    plotting_tool_data_dir = plotting_tool_path / "static/data"

    if not plotting_tool_data_dir.exists():
        print(f"❌ PlottingTool data directory not found: {plotting_tool_data_dir}")
        sys.exit(1)

    # Track results
    results = {
        "County Boundaries": False,
        "Wetlands": False,
        "FEMA Flood": False,
        "Soil": False,
        "Parcel Boundaries": False,
        "Sewer": False,
        "Git Push": False
    }

    # Upload each layer
    results["County Boundaries"] = upload_county_boundaries(county_name, plotting_tool_data_dir)
    results["Wetlands"] = upload_wetlands(county_name, plotting_tool_data_dir)
    results["FEMA Flood"] = upload_fema_layers(county_name, plotting_tool_data_dir)
    results["Soil"] = upload_soil_data(county_name, plotting_tool_data_dir)
    if results["Soil"]:
        document_soil_colors(county_name, plotting_tool_data_dir)
    results["Parcel Boundaries"] = upload_parcel_boundaries(county_name, plotting_tool_data_dir)
    results["Sewer"] = upload_sewer_data(county_name, plotting_tool_data_dir)

    # Git commit and push
    results["Git Push"] = git_commit_and_push(plotting_tool_path, county_name)

    # Summary
    print(f"\n" + "=" * 80)
    print(f"📊 Upload Summary:")
    print(f"=" * 80)

    for layer, success in results.items():
        status = "✅" if success else "⚠️"
        print(f"{status} {layer}")

    # Overall status
    all_success = all(results.values())

    if all_success:
        print(f"\n✅ All layers uploaded and pushed to git successfully!")
        sys.exit(0)
    else:
        print(f"\n⚠️ Some layers failed to upload, check details above")
        sys.exit(1)


if __name__ == "__main__":
    main()
