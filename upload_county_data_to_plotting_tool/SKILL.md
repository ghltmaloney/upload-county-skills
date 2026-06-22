# Skill 12: Upload County Data to PlottingTool (PMTiles)

Converts a county's GIS layers straight to **PMTiles vector tilesets** and pushes them to the PlottingTool mapping interface. The plotting tool serves every map layer as PMTiles (vector tiles), **not** GeoJSON, so this produces drop-in `.pmtiles` files. Automatically commits and pushes to git master.

## Overview

- **Input:** County name (e.g., "ALEXANDER COUNTY")
- **Output:** `.pmtiles` files in PlottingTool `static/data/` folder + git push
- **Time:** ~1-3 minutes per county
- **Status:** Fully automated ✅

## What It Does

1. Converts each county GIS layer from a shapefile directly to PMTiles
2. Reprojects to EPSG:4326, keeps only the fields the map needs
3. gzip-compresses tiles with per-zoom simplification (lossless on screen)
4. Stages, commits, and pushes the `.pmtiles` to git master

## Layers Uploaded

Every tile is EPSG:4326, minzoom 6, gzip + `SIMPLIFICATION=4`.

| Layer | Source | Output File | MVT layer | Fields kept | maxzoom |
|-------|--------|-------------|-----------|-------------|---------|
| Parcel Boundaries | County Shapefiles/ | `{county}_parcels.pmtiles` | `parcels` | (geometry) | 15 |
| Wetlands | County Wetlands/ | `{county}_wetlands.pmtiles` | `wetlands` | (geometry) | 14 |
| Soil Map | County Soil/ (SSURGO soilmu_a) | `{county}_soil.pmtiles` | `soil` | `MUSYM` | 14 |
| FEMA Flood Areas | FEMA/V_E_FLD_HAZ_AR | `{county}_v_e_fld_haz_ar.pmtiles` | `fema_area` | `ZONE_LID_V`, `SFHA_TF` | 14 |
| FEMA Flood Lines | FEMA/V_E_FLD_HAZ_LN | `{county}_v_e_fld_haz_ln.pmtiles` | `fema_lines` | (geometry) | 14 |
| Elevation Contours | County Contours/ | `{county}_contours.pmtiles` | `contours` | `elevation` | 14 |

> County boundaries and sewer are **not** produced here: the app draws county outlines from a single state-wide layer, and sewer is served from the database, not as a map tile.

## Requirements

- Python 3.6+
- `geopandas` + **`pyogrio` built with the PMTiles driver** (GDAL ≥ 3.8). Verify: `python3 -c "import pyogrio; print('PMTiles' in pyogrio.list_drivers())"`
- `git` CLI available
- PlottingTool repository cloned and accessible
- The county's shapefiles already downloaded (skills 1-11)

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
