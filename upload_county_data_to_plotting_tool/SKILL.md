# Skill 12: Upload County Data to PlottingTool

Converts all county GIS data (shapefiles, GeoJSON) to standardized GeoJSON format and uploads to the PlottingTool mapping interface. Automatically commits and pushes to git main/master.

## Overview

- **Input:** County name (e.g., "ALEXANDER COUNTY")
- **Output:** GeoJSON files in PlottingTool `static/data/` folder + git push
- **Time:** ~2-5 minutes per county
- **Status:** Fully automated ✅

## What It Does

1. Converts all county GIS layers from shapefiles to GeoJSON
2. Merges multiple FEMA shapefiles into single layer
3. Uploads to PlottingTool static/data directory
4. Stages, commits, and pushes changes to git main/master

## Layers Uploaded

| Layer | Source | Format | Output File |
|-------|--------|--------|-------------|
| County Boundaries | County Boundaries/ | SHP → GeoJSON | `{county}_county_boundaries.geojson` |
| Wetlands | County Wetlands/ | SHP → GeoJSON | `{county}_wetlands.geojson` |
| FEMA Flood Zones | FEMA/ | Multiple SHP → merged GeoJSON | `{county}_fema_flood.geojson` |
| Soil Map | County Soil/ | GeoJSON (copied) | `{county}_soil.geojson` |
| Parcel Boundaries | County Shapefiles/ | SHP → GeoJSON | `{county}_parcels.geojson` |
| Sewer Lines/Manholes | Sewer Lines and Manholes/ | SHP or GeoJSON (optional) | `{county}_sewer.geojson` |
| Elevation Contours | County Contours/ | SHP → GeoJSON | `{county}_contours.geojson` |

## Requirements

- Python 3.6+
- `geopandas` library (for shapefile conversion)
- `git` CLI available
- PlottingTool repository cloned and accessible
- All previous skills (1-11) must have been run for the county

## Installation

```bash
pip install geopandas
```

## Execution

```bash
cd /home/artie/.openclaw/workspace/skills/upload_county_data_to_plotting_tool
python3 run.py "ALEXANDER COUNTY"
```

## Output Example

```
📤 Uploading ALEXANDER COUNTY data to PlottingTool...
================================================================================
📍 Uploading County Boundaries...
   ✓ Saved: alexander_county_boundaries.geojson
🌿 Uploading Wetlands...
   ✓ Saved: alexander_wetlands.geojson
🌊 Uploading FEMA Flood Data...
   Found 161 FEMA shapefiles, merging...
   ✓ Saved: alexander_fema_flood.geojson (12,847 features)
🌱 Uploading Soil Data...
   ✓ Saved: alexander_soil.geojson
📦 Uploading Parcel Boundaries...
   ✓ Saved: alexander_parcels.geojson
🚰 Uploading Sewer Data...
   ⚠️ Sewer folder is empty, skipping
⛰️ Uploading Contours/Elevation...
   ✓ Saved: alexander_contours.geojson
📤 Committing and pushing to git...
   ✓ Committed and pushed to main/master

================================================================================
📊 Upload Summary:
================================================================================
✅ County Boundaries
✅ Wetlands
✅ FEMA Flood
✅ Soil
✅ Parcel Boundaries
✅ Sewer
✅ Contours
✅ Git Push

✅ All layers uploaded and pushed to git successfully!
```

## Git Behavior

After uploading all layers, Skill 12 automatically:
1. Stages all GeoJSON files: `git add -A`
2. Creates commit: `feat: upload county data layers to plotting tool (timestamp)`
3. Pushes to main/master: `git push origin master`

**Note:** Ensure you have write permissions to the PlottingTool repository before running.

## Next Steps

After Skill 12 completes:
1. All GeoJSON files are ready in PlottingTool
2. Update `templates/land_mapping_final.html` to load the new county layers
3. Test map visualization in the web interface
4. Configure layer toggles/legends if needed

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `geopandas` not found | Install: `pip install geopandas` |
| Sewer data missing | This is normal; skill skips empty sewer folders |
| Git push fails | Check git authentication and write permissions |
| County folder not found | Ensure all Skills 1-11 have been run for the county |
| Coordinate system error | Skills convert all data to WGS84 (EPSG:4326) automatically |

## Dependencies in Workflow

- **Requires:** All Skills 1-11 to have been run first
- **Updates:** PlottingTool `static/data/` with new county GeoJSON files
- **Triggers:** Git commit and push to main/master

## Architecture Notes

- All shapefiles are converted to **WGS84 (EPSG:4326)** for consistency
- FEMA layers are merged into a single multi-feature GeoJSON (better performance)
- Sewer data is optional; skill skips if folder is empty
- Git operations assume PlottingTool is a git repository with `main` or `master` branch
