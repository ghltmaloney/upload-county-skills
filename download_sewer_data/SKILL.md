# Download Sewer Data

## Overview
Searches for and downloads sewer lines and manholes shapefiles for a county. Automatically extracts city list from county data and opens search tabs for both county-level and city-level data.

## Purpose
- Search for county-level sewer/manhole shapefiles
- Fallback to city-level searches if county data unavailable
- Open Chromium browser with relevant search results
- Organize sewer data in dedicated county folder
- Support infrastructure and utility analysis

## Input
- **County Name** (required): NC county name (e.g., "ALAMANCE COUNTY")

## Output
- **Sewer Folder**: `/home/artie/Desktop/[COUNTY_NAME]/Sewer Lines and Manholes/`
- **Browser**: Chromium with multiple search tabs
- **Result JSON**: `/tmp/download_sewer_data_result.json`

## Key Features
- Auto-extracts cities from county CSV
- Opens county-level search first
- Opens city-level searches (up to 5 cities)
- Uses Google search for data sources
- Multiple browser tabs for comprehensive search
- Creates ready-to-use sewer folder

## Search Strategy
```
1. County-level search:
   "[COUNTY_NAME] county sewer lines manholes shapefile NC"

2. City-level searches (for each city found):
   "[CITY_NAME] NC sewer lines manholes shapefile"
```

## Result Structure
```json
{
  "status": "success",
  "action": "opened_browser",
  "county": "ALAMANCE COUNTY",
  "browser": "chromium",
  "search_tabs": 6,
  "cities_found": 5,
  "cities": ["Burlington", "Elon", "Graham", "Mebane", "Swepsonville"],
  "sewer_folder": "/home/artie/Desktop/ALAMANCE_COUNTY/Sewer Lines and Manholes",
  "instructions": "Download sewer shapefiles and place in: /home/artie/Desktop/ALAMANCE_COUNTY/Sewer Lines and Manholes",
  "timestamp": "2026-04-14T...",
  "error": null
}
```

## Usage
```bash
python3 run.py "ALAMANCE COUNTY"
```

## Browser Behavior
- **First tab**: County-level sewer data search
- **Additional tabs**: City-level searches (up to 5 cities)
- **Max tabs**: 6 (1 county + 5 cities)

## Workflow
```
Skill 9: Download Sewer Data
  ↓
Extract cities from county CSV
  ↓
Open Chromium with search tabs
  ↓
County search: "[County] sewer lines/manholes"
  ↓
City searches: "[City] sewer lines/manholes" (×5)
  ↓
User manually downloads shapefiles
  ↓
Place files in: Sewer Lines and Manholes/
  ↓
Ready for utility analysis
```

## Notes
- Manual download required (web search assistance)
- Automatically creates folder structure
- Extracts actual cities from county data
- Searches limited to first 5 cities to avoid tab overload
- Google search used as universal data source finder
- Files can then be processed for further analysis

## Data Integration
Once sewer shapefiles are downloaded and placed in the folder:
```
/home/artie/Desktop/[COUNTY_NAME]/
├── Sewer Lines and Manholes/
│   ├── [county]_sewer_lines.shp
│   ├── [county]_manholes.shp
│   └── [supporting files...]
└── [other county data...]
```
