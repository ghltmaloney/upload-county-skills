# Download Flood Data

## Overview
Opens the NC FRIS (Flood Risk Information System) website and automatically selects the specified county for flood risk data download.

## Purpose
- Open official NC FRIS website in browser
- Automatically select the specified county
- Provide easy access to county-specific flood risk/inundation data
- Support flood risk mapping and property assessment
- Organize flood data in dedicated county folder

## Input
- **County Name** (required): NC county name (e.g., "ALAMANCE COUNTY")

## Output
- **Flood Data Folder**: `/home/artie/Desktop/[COUNTY_NAME]/Flood Data/`
- **Browser**: Chromium opens with fris.nc.gov/download (county pre-selected)
- **Result JSON**: `/tmp/download_flood_data_result.json`

## Key Features
- Opens NC FRIS website in Chromium browser (regular window)
- Automatically selects the specified county from dropdown
- Automatically clicks Search button
- Automatically finds and clicks Effective Shapefiles Download link
- Waits 120 seconds for download to complete
- Automatically closes browser window after download
- Creates organized folder structure per county
- County FIPS code mapping built-in
- Fully automated end-to-end download process

## Data Source
NC FRIS (Flood Risk Information System) - https://fris.nc.gov/download

## Result Structure
```json
{
  "status": "success",
  "action": "opened_and_selected",
  "county": "ALAMANCE COUNTY",
  "fips_code": "001",
  "browser": "chromium",
  "url": "https://fris.nc.gov/download",
  "flood_folder": "/home/artie/Desktop/ALAMANCE_COUNTY/Flood Data",
  "instructions": "Click 'Search' to download flood data for ALAMANCE COUNTY, then place files in: /home/artie/Desktop/ALAMANCE_COUNTY/Flood Data",
  "timestamp": "2026-04-14T...",
  "error": null
}
```

## Usage
```bash
python3 run.py "ALAMANCE COUNTY"
```

## Supported Counties
All 100 NC counties are supported

## Workflow
```
Skill 9: Download Flood Data
  ↓
Create Flood Data folder
  ↓
Open Chromium with fris.nc.gov/download
  ↓
Automatically select county from dropdown
  ↓
Click Search button
  ↓
Find and click Effective Shapefiles Download link
  ↓
Wait 120 seconds for download to complete
  ↓
Close browser window
  ↓
Files ready in: Flood Data/
  ↓
Ready for flood risk analysis
```

## Notes
- Requires Chromium browser installed
- Fully automated download process
- Waits 120 seconds for large shapefile downloads
- FRIS provides inundation zones and flood models
- Files downloaded automatically to default Downloads folder
- Internet connection required to access FRIS
- Browser window closes automatically after download

## Data Integration
Once flood shapefiles are downloaded and placed in the folder:
```
/home/artie/Desktop/[COUNTY_NAME]/
├── Flood Data/
│   ├── [flood_shapefiles...]
│   └── [supporting files...]
└── [other county data...]
```
