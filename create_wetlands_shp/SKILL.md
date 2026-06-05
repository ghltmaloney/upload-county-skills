# Create Wetlands Shapefile

## Overview
Extracts NC wetlands data from the local NC geodatabase and clips it to the county boundary created by Skill 7, saving as a shapefile.

## Purpose
- Reads wetlands from local NC geodatabase
- Clips wetlands to county boundary from Skill 7
- Exports as ESRI shapefile format
- Supports analysis and mapping of wetland areas

## Input
- **County Name** (required): NC county name (e.g., "ALAMANCE COUNTY")

## Output
- **Shapefile Files**: `.shp`, `.shx`, `.dbf`, `.prj` files
- **Location**: `/home/artie/Desktop/[COUNTY_NAME]/County Wetlands/`
- **Filename**: `[county_name_lowercase]_wetlands.shp`
- **Result JSON**: `/tmp/create_wetlands_shp_result.json`

## Requirements
- **Skill 7** must be run first to create the county boundary shapefile
- Boundary shapefile should be at: `/home/artie/Desktop/[COUNTY_NAME]/County Boundaries/[county]_boundary.shp`
- **NC Geodatabase**: `NC_geodatabase_wetlands.gdb` must be placed in `~/Downloads/` folder

## Key Features
- Reads from local NC geodatabase (fast and reliable)
- Uses pre-created county boundary from Skill 7
- Spatial mask for efficient data extraction
- Handles CRS projection alignment automatically
- Clips wetlands to precise county boundary
- Provides feature count and attribute information

## Data Sources
1. **Wetlands Data**: NC_geodatabase_wetlands.gdb (local file)
2. **County Boundary**: From Skill 7 output (pre-created shapefile)

## Result Structure
```json
{
  "status": "success",
  "county": "ALAMANCE COUNTY",
  "shapefile_path": "/home/artie/Desktop/ALAMANCE_COUNTY/County Wetlands/alamance_county_wetlands.shp",
  "wetlands_folder": "/home/artie/Desktop/ALAMANCE_COUNTY/County Wetlands",
  "wetlands_found": 1234,
  "columns": ["geometry", "attribute1", "attribute2", ...],
  "timestamp": "2026-04-14T...",
  "error": null
}
```

## Usage
```bash
python3 run.py "ALAMANCE COUNTY"
```

## Notes
- Requires NC_geodatabase_wetlands.gdb in ~/Downloads/ folder
- Uses spatial mask for efficient clipping (faster than full load)
- Large counties may take several minutes to process
- The shapefile is ready for GIS analysis and mapping
- Use with parcel data for wetland overlay analysis
