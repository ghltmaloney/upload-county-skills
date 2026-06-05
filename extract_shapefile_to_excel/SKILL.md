---
name: extract_shapefile_to_excel
description: Extract shapefile DBF data to CSV with NC_COUNTYNAME_COUNTY_DATE naming
input_required: ["county_name"]
output_file: /tmp/extract_shapefile_result.json
---

# Extract Shapefile to CSV

**This skill extracts all attribute data from shapefiles and exports to Excel.**

## INPUT
- `county_name` (string, required): NC county name (e.g., "ALAMANCE COUNTY")

## HOW IT WORKS

I read the polygon DBF file from County Shapefiles folder using dbfread with proper encoding, clean the data, and export to Excel.

**Source:** `/home/artie/Desktop/{COUNTY_NAME}/County Shapefiles/nc_{county}_parcels_poly.dbf`
- Reads polygon (.dbf) attributes only
- Cleans binary data and handles encoding properly (latin-1)
- Removes null bytes and whitespace

**CSV File Name:** `NC_{COUNTY}_COUNTY_{MM.DD.YYYY}.csv`
- Example: `NC_ALAMANCE_COUNTY_04.09.2026.csv` (today's date)
- Saved to: `/home/artie/Desktop/{COUNTY_NAME}/`

## EXECUTION STEPS

**Step 1:** Validate county folder exists
- Check `/home/artie/Desktop/{COUNTY_NAME}/County Shapefiles/` exists
- Verify .dbf files are present

**Step 2:** Read DBF files with dbfread
- Use encoding='latin-1' for proper character handling
- Use ignore_missing_memofile=True for robustness
- Use raw=True to get raw bytes for cleaning

**Step 3:** Clean the data
- Convert bytes to strings (handle null bytes)
- Strip whitespace
- Preserve numbers as-is
- Handle None/empty values

**Step 4:** Create DataFrame & Filter Columns
- Convert cleaned records to pandas DataFrame
- Keep only required columns (18 columns):
  - ALTPARNO, GISACRES, IMPROVVAL, LANDVAL, PARVAL, SITEADD, SCITY, SSTATE, SZIP, CNTYNAME, LEGDECFULL, OWNNAME, OWNNAME2, MAILADD, MCITY, MSTATE, MZIP, TRANSFDATE
- Delete all other columns
- Rename columns to user-friendly names (see notes)

**Step 5:** Write to CSV
- Create CSV file with filtered data:
  - Only 18 columns with clean names
  - All polygon parcel records
- Each column = required field
- Each row = parcel record

**Step 6:** Save results to `/tmp/extract_shapefile_result.json`
- `status`: "success" or "error"
- `county`: County name
- `csv_file`: Path to created CSV
- `parcel_rows`: Number of parcel records exported
- `file_size_mb`: Size of CSV file
- `timestamp`: Completion time

## EXAMPLE INVOKE

```
Extract Alamance County shapefile to Excel
```

**I will:**
1. Find `/home/artie/Desktop/ALAMANCE_COUNTY/County Shapefiles/nc_alamance_parcels_poly.dbf`
2. Read polygon DBF file
3. Clean and convert data
4. Create `NC_ALAMANCE_COUNTY_2026-04-09.csv`
5. Save to `/home/artie/Desktop/ALAMANCE_COUNTY/`
6. Report rows exported (instant - CSV is very fast!)

## OUTPUT

```json
{
  "status": "success",
  "county": "ALAMANCE COUNTY",
  "csv_file": "/home/artie/Desktop/ALAMANCE_COUNTY/NC_ALAMANCE_COUNTY_04.09.2026.csv",
  "csv_filename": "NC_ALAMANCE_COUNTY_04.09.2026.csv",
  "parcel_rows": 78575,
  "columns_exported": 18,
  "file_size_mb": 4.2,
  "timestamp": "2026-04-09T15:30:00.000000",
  "error": null
}
```

## REQUIREMENTS

- Shapefile already downloaded via `download_nc_parcels` skill
- Python libraries: dbfread, pandas
- County Shapefiles folder must exist with nc_{county}_parcels_poly.dbf file

## COLUMN MAPPING

**18 Required Columns (Original → Renamed):**
1. ALTPARNO → APN
2. GISACRES → Lot(Acres)
3. IMPROVVAL → Improvement Value
4. LANDVAL → Land Value
5. PARVAL → Total Assesed Value
6. SITEADD → Address
7. SCITY → City
8. SSTATE → State
9. SZIP → Zip Code
10. CNTYNAME → County
11. LEGDECFULL → Legal Description
12. OWNNAME → Owner 1 Name
13. OWNNAME2 → Owner 2 Name
14. MAILADD → Mailing Address
15. MCITY → Mailing City
16. MSTATE → Mailing State
17. MZIP → Mailing Zip Code
18. TRANSFDATE → Sold Date

## NOTES

- Handles latin-1 encoding for NC parcel data
- Cleans binary/null byte data automatically
- Exports polygon parcel data only (78K+ records)
- Filters to 18 required columns only, all others deleted
- Renames columns using the mapping above
- File named with today's date (MM.DD.YYYY format, e.g., 04.09.2026)
- Standard CSV format (comma-separated values)
- Creates new CSV file each invocation (overwrites previous)
- Processing is very fast (30-60 seconds total)
- CSV file ~4-5 MB (filtered to 18 columns only)
