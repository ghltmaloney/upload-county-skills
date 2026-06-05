# Create County Boundaries Shapefile

## Overview
Downloads US Census county boundaries and creates a shapefile for a specific North Carolina county.

## Purpose
- Downloads official TIGER county boundaries from US Census
- Creates a precise polygon of the county boundary
- Exports as ESRI shapefile format
- Used for clipping/overlaying other spatial data

## Input
- **County Name** (required): NC county name (e.g., "ALAMANCE COUNTY")

## Output
- **Shapefile Files**: `.shp`, `.shx`, `.dbf`, `.prj` files
- **Location**: `/home/artie/Desktop/[COUNTY_NAME]/County Boundaries/`
- **Filename**: `[county_name_lowercase]_boundary.shp`
- **Result JSON**: `/tmp/create_county_boundaries_shp_result.json`

## Key Features
- Downloads from USGS TIGER 2023 county boundaries
- Automatically filters for North Carolina and specific county
- Provides area calculation in square miles
- Includes CRS information
- Outputs complete shapefile with all supporting files

## Data Source
US Census Bureau TIGER 2023 County Boundaries

## Result Structure
```json
{
  "status": "success",
  "county": "ALAMANCE COUNTY",
  "shapefile_path": "/home/artie/Desktop/ALAMANCE_COUNTY/County Boundaries/alamance_county_boundary.shp",
  "boundaries_folder": "/home/artie/Desktop/ALAMANCE_COUNTY/County Boundaries",
  "boundary_features": 1,
  "area_sqmi": 425.5,
  "crs": "EPSG:4326",
  "columns": ["geometry", "STATEFP", "NAME", ...],
  "timestamp": "2026-04-14T...",
  "error": null
}
```

## Usage
```bash
python3 run.py "ALAMANCE COUNTY"
```

## Notes
- Creates a single polygon feature for the county boundary
- CRS is EPSG:4326 (WGS84)
- Can be used to clip other shapefiles (wetlands, etc.)
- Used as foundation for other spatial analysis
