---
name: download_nc_parcels
description: Download latest parcels ZIP file from NC OneMap S3 for any NC county
input_required: ["county_name"]
output_file: /tmp/download_nc_parcels_result.json
---

# Download NC Parcels

**This skill downloads the latest parcels data for any NC county directly from S3.**

## INPUT
- `county_name` (string, required): NC county name (e.g., "ALAMANCE COUNTY")

## HOW IT WORKS

I download the latest parcels ZIP file directly from S3:
- Pattern: `https://s3.amazonaws.com/dit-cgia-gis-data/NCOM-data/parcels/{county_lowercase}-parcels-{latest_date}.zip`
- Example: `https://s3.amazonaws.com/dit-cgia-gis-data/NCOM-data/parcels/alamance-parcels-01-07-2026.zip`

## EXECUTION STEPS

**Step 1:** Create county folder on Desktop
- Path: `/home/artie/Desktop/{COUNTY_NAME}/`
- Example: `/home/artie/Desktop/ALAMANCE_COUNTY/`

**Step 2:** Fetch latest version date from nconemap.gov
- Query the nconemap parcel data API to find the latest release date for the county
- Or use known latest versions

**Step 3:** Construct and download S3 URL
- Build S3 URL: `https://s3.amazonaws.com/dit-cgia-gis-data/NCOM-data/parcels/{county}-parcels-{date}.zip`
- Download file to county folder
- Show progress (% complete, MB downloaded)

**Step 4:** Unzip the downloaded file
- Create subfolder: `/home/artie/Desktop/{COUNTY_NAME}/County Shapefiles/`
- Extract ZIP into this subfolder
- Contents will include shapefile components (.shp, .shx, .dbf, .prj, etc.)
- Report extracted files

**Step 5:** Delete the ZIP file
- Remove the ZIP file after successful extraction
- Keep only the extracted shapefile components in County Shapefiles folder

**Step 6:** Save results to `/tmp/download_nc_parcels_result.json`
- `status`: "success" or "error"
- `county`: County name
- `county_folder`: Desktop path
- `files_downloaded`: List of extracted files (ZIP deleted)
- `timestamp`: Completion time
- `error`: Any error message

## EXAMPLE INVOKE

```
Let's capture info for Alamance County
```

**I will:**
1. Create `/home/artie/Desktop/ALAMANCE_COUNTY/`
2. Download `alamance-parcels-01-07-2026.zip` (30.4 MB)
3. Create `/home/artie/Desktop/ALAMANCE_COUNTY/County Shapefiles/` subfolder
4. Unzip the file into County Shapefiles (extracts .shp, .shx, .dbf, .prj files)
5. Delete the ZIP file
6. Save results to `/tmp/download_nc_parcels_result.json`
7. Report completion with extracted files

## OUTPUT

```json
{
  "status": "success",
  "county": "ALAMANCE COUNTY",
  "county_folder": "/home/artie/Desktop/ALAMANCE_COUNTY",
  "shapefile_folder": "/home/artie/Desktop/ALAMANCE_COUNTY/County Shapefiles",
  "files_downloaded": [
    "nc_alamance_parcels_poly.shp",
    "nc_alamance_parcels_poly.shx",
    "nc_alamance_parcels_poly.dbf",
    "nc_alamance_parcels_poly.prj",
    "nc_alamance_parcels_pt.shp",
    "nc_alamance_parcels_pt.shx",
    "nc_alamance_parcels_pt.dbf",
    "nc_alamance_parcels_pt.prj",
    "nc_alamance_parcels_metadata.txt"
  ],
  "timestamp": "2026-04-09T11:32:00.730818",
  "error": null
}
```

## NOTES

- County names: "ALAMANCE COUNTY", "WAKE COUNTY", etc. (uppercase with space)
- Downloads latest version available (no version selection needed)
- ZIP is automatically extracted and deleted (only shapefile components remain)
- Extracted files: .shp, .shx, .dbf, .prj (ready for GIS use)
- Folder structure:
  ```
  /home/artie/Desktop/ALAMANCE_COUNTY/
  └── County Shapefiles/
      ├── nc_alamance_parcels_poly.shp
      ├── nc_alamance_parcels_poly.shx
      ├── nc_alamance_parcels_poly.dbf
      └── ... (other components)
  ```
- ZIP saved to Desktop only temporarily, then deleted
- County Shapefiles subfolder contains all extracted files
