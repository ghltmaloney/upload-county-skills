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
2. **Converts** straight to a **PMTiles vector tileset** (layer `parcels`, geometry only, reprojected to EPSG:4326)
3. **Compresses** internally: gzip tiles + per-zoom `SIMPLIFICATION=4` (lossless at display resolution), minzoom 6 / maxzoom 15
4. **Writes** to: `PlottingTool/static/data/durham_parcels.pmtiles`
5. **Commits** with message: `"feat: add Durham County parcel boundaries layer (pmtiles)"`
6. **Pushes** to `origin/master`

The plotting tool renders parcel boundaries as PMTiles (vector tiles), not GeoJSON, so this is the drop-in format it expects.

## Output

```
✅ Parcel Boundaries PMTiles
✅ Git Push
✅ Parcel boundaries uploaded and pushed to master!
```

## Requirements

- Parcel shapefile must exist: `~/Desktop/{COUNTY_COUNTY}/County Shapefiles/nc_{county}_parcels_poly.shp`
- `geopandas` + `pyogrio` with the PMTiles driver (GDAL ≥ 3.8): `pip install 'pyogrio>=0.8' geopandas`
- Git repository configured
