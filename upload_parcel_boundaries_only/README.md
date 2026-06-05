# Upload Parcel Boundaries Only

Lightweight script to upload **only** parcel boundary layer (skip all other layers like wetlands, FEMA, soil, sewer, contours).

Use this when you want to quickly update just the parcel boundaries for a county without waiting for the full Skill 11 workflow.

## Usage

```bash
cd /home/artie/.openclaw/workspace/skills/upload_parcel_boundaries_only
python3 run.py "DURHAM COUNTY"
```

## What It Does

1. **Reads** parcel shapefile: `~/Desktop/DURHAM_COUNTY/County Shapefiles/nc_durham_parcels_poly.shp`
2. **Converts** to GeoJSON with geopandas (auto-reprojects to WGS84 if needed)
3. **Compresses** with gzip if file > 50MB (keeps uncompressed version if < 50MB)
4. **Uploads** to: `PlottingTool/static/data/durham_parcels.geojson` or `.geojson.gz`
5. **Commits** with message: `"feat: add Durham County parcel boundaries layer"`
6. **Pushes** to `origin/master`

## Output

```
✅ Parcel Boundaries Upload
✅ Git Push
✅ Parcel boundaries uploaded and pushed to master!
```

## Requirements

- Parcel shapefile must exist: `~/Desktop/{COUNTY_COUNTY}/County Shapefiles/nc_{county}_parcels_poly.shp`
- geopandas installed: `pip install geopandas`
- Git repository configured
