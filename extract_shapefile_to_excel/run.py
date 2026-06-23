#!/usr/bin/env python3
"""
Extract Shapefile to CSV - NC Parcel Data Extraction
Exports comprehensive parcel data with computed and empty fields
Includes road frontage calculation
"""

from dbfread import DBF
import pandas as pd
from datetime import datetime
import json
import os
import sys
from tqdm import tqdm
import warnings
import time
warnings.filterwarnings("ignore")

# Source DBF columns needed for extraction
SOURCE_COLUMNS = {
    'ALTPARNO': 'APN',
    'GISACRES': 'Acreage',
    'IMPROVVAL': 'Improvement Value',
    'LANDVAL': 'Land Value',
    'PARVAL': 'Total Assesed Value',
    'SITEADD': 'Address',
    'SCITY': 'City',
    'SSTATE': 'State',
    'SZIP': 'Zip Code',
    'CNTYNAME': 'County',
    'OWNNAME': 'Owner 1 Name',
    'OWNNAME2': 'Owner 2 Name',
    'MAILADD': 'Mailing Address',
    'MCITY': 'Mailing City',
    'MSTATE': 'Mailing State',
    'MZIP': 'Mailing Zip Code',
    'SALEDATE': 'Sold Date'
}

# Final column order for export
FINAL_COLUMN_ORDER = [
    'APN',
    'Acreage',
    'Full Address',
    'Road Frontage',
    'Market Price $/AC - Internal',
    'Market Price $ - Internal',
    'Blind Offer',
    'Blind Offer %',
    'Improvement Value',
    'Land Value',
    'Total Assesed Value',
    'Address',
    'City',
    'State',
    'Zip Code',
    'County',
    'Land Type',
    'Latitude',
    'Longitude',
    'Full Owner Name',
    'Owner 1 Name',
    'Owner 1 First Name',
    'Owner 1 Last Name',
    'Owner 2 Name',
    'Owner 2 First Name',
    'Owner 2 Last Name',
    'Full Mailing Address',
    'Mailing Address',
    'Mailing City',
    'Mailing State',
    'Mailing Zip Code',
    'Sold Date'
]

def clean_data(value):
    """Clean data values from DBF records"""
    if isinstance(value, bytes):
        # Remove null bytes, decode with latin-1, strip whitespace
        value = value.replace(b'\x00', b'').decode('latin-1').strip()
    elif isinstance(value, str):
        value = value.strip()
    elif isinstance(value, (int, float)):
        return value
    return value if value else None

def extract_shapefile(county_name):
    """
    Extract shapefile DBF data and export with computed and empty fields

    Args:
        county_name (str): NC county name (e.g., "ALAMANCE COUNTY")

    Returns:
        dict: Result JSON with status, file path, row count, etc.
    """
    total_start = time.time()
    try:
        # Process start time
        # Determine county folder name (replace spaces with underscores)
        county_folder_name = county_name.upper().replace(' ', '_')
        county_folder = os.path.join(os.path.join(os.path.expanduser("~"), "Desktop"), county_folder_name)
        shapefile_folder = os.path.join(county_folder, "County Shapefiles")

        # Validate folder exists
        if not os.path.exists(shapefile_folder):
            return {
                "status": "error",
                "county": county_name,
                "csv_file": None,
                "error": f"Shapefile folder not found: {shapefile_folder}"
            }

        # Check which APN column to use (ALTPARNO or PARNO)
        county_part = county_name.split()[0].lower()
        dbf_path = os.path.join(shapefile_folder, f"nc_{county_part}_parcels_poly.dbf")

        if os.path.exists(dbf_path):
            try:
                dbf = DBF(dbf_path, encoding='latin-1', ignore_missing_memofile=True)
                altparno_count = 0
                for record in dbf:
                    if record.get('ALTPARNO'):
                        altparno_count += 1

                # If ALTPARNO is fully empty, use PARNO
                if altparno_count == 0:
                    apn_column = 'PARNO'
                else:
                    apn_column = 'ALTPARNO'
            except:
                apn_column = 'PARNO'
        else:
            apn_column = 'PARNO'

        # Update SOURCE_COLUMNS with the correct APN column
        SOURCE_COLUMNS[apn_column] = 'APN'
        if apn_column == 'PARNO' and 'ALTPARNO' in SOURCE_COLUMNS:
            del SOURCE_COLUMNS['ALTPARNO']

        # Find the polygon DBF file
        # Search for any *_parcels_poly.dbf file in the shapefile folder
        dbf_path = None
        dbf_filename = None
        for file in os.listdir(shapefile_folder):
            if file.endswith('_parcels_poly.dbf'):
                dbf_path = os.path.join(shapefile_folder, file)
                dbf_filename = file
                break

        if not dbf_path or not os.path.exists(dbf_path):
            return {
                "status": "error",
                "county": county_name,
                "csv_file": None,
                "error": f"DBF file not found in {shapefile_folder}"
            }

        print(f"📂 Processing {county_name}...")
        print(f"Reading {dbf_filename}...", end=" ", flush=True)

        # Read DBF with proper encoding
        step_start = time.time()
        table = DBF(
            dbf_path,
            encoding='latin-1',
            ignore_missing_memofile=True,
            raw=True
        )

        # Convert to DataFrame with cleaned data
        records = []
        for record in tqdm(table, desc="Reading records"):
            records.append({k: clean_data(v) for k, v in record.items()})
        df = pd.DataFrame(records)
        step_time = time.time() - step_start
        print(f"✅ {len(df)} rows ({step_time:.1f}s)")

        # Filter to source columns only
        source_columns = list(SOURCE_COLUMNS.keys())
        missing_columns = [col for col in source_columns if col not in df.columns]

        if missing_columns:
            return {
                "status": "error",
                "county": county_name,
                "csv_file": None,
                "error": f"Missing columns in DBF: {missing_columns}"
            }

        # Keep only source columns
        df = df[source_columns]

        # Rename source columns to user-friendly names
        df.rename(columns=SOURCE_COLUMNS, inplace=True)
        print(f"Read {len(df.columns)} source columns", flush=True)

        # Ensure APN is always string (preserves leading zeros)
        df['APN'] = df['APN'].astype(str).str.strip()

        # Create computed and empty columns
        print(f"Creating computed and empty columns...", end=" ", flush=True)
        step_start = time.time()

        # Clean City column: if it contains "County" or "Jurisdiction", set to blank
        df['City'] = df['City'].fillna('')
        city_lower = df['City'].str.lower()
        mask_city = ~city_lower.str.contains('county|jurisdiction', na=False)
        df.loc[~mask_city, 'City'] = ''

        # Normalize text columns to strings so NaN/float values don't break the
        # joins below (some source records have empty owner/mailing fields).
        for _c in ['Owner 1 Name', 'Owner 2 Name', 'Mailing Address',
                   'Mailing City', 'Mailing State', 'Mailing Zip Code']:
            if _c in df.columns:
                df[_c] = df[_c].fillna('').astype(str).replace('nan', '').str.strip()

        # Full Owner Name: concat Owner 1 Name and Owner 2 Name
        df['Full Owner Name'] = df.apply(
            lambda row: ', '.join(
                filter(None, [row['Owner 1 Name'], row['Owner 2 Name']])
            ) if any([row['Owner 1 Name'], row['Owner 2 Name']]) else '',
            axis=1
        )

        # Full Mailing Address: concat Mailing Address, Mailing City, Mailing State, Mailing Zip Code
        df['Full Mailing Address'] = df.apply(
            lambda row: ', '.join(
                filter(None, [
                    row['Mailing Address'],
                    row['Mailing City'],
                    row['Mailing State'],
                    row['Mailing Zip Code']
                ])
            ) if any([row['Mailing Address'], row['Mailing City'], row['Mailing State'], row['Mailing Zip Code']]) else '',
            axis=1
        )

        # Empty columns
        empty_columns = [
            'Full Address',
            'Road Frontage',
            'Market Price $/AC - Internal',
            'Market Price $ - Internal',
            'Blind Offer',
            'Blind Offer %',
            'Land Type',
            'Latitude',
            'Longitude',
            'Owner 1 First Name',
            'Owner 1 Last Name',
            'Owner 2 First Name',
            'Owner 2 Last Name',
            'School District'
        ]

        for col in empty_columns:
            df[col] = ''

        step_time = time.time() - step_start
        print(f"✅ {len(empty_columns)} empty columns ({step_time:.1f}s)", flush=True)

        # Reorder columns to final order
        print(f"Reordering columns...", end=" ", flush=True)
        df = df[FINAL_COLUMN_ORDER]
        print(f"✅", flush=True)

        # Filter: keep rows where Improvement Value < 10% of Total Assessed Value
        print(f"Filtering by improvement value ratio...", end=" ", flush=True)
        step_start = time.time()
        initial_count = len(df)

        # Convert to numeric, handling NaN/empty values
        df['Improvement Value'] = pd.to_numeric(df['Improvement Value'], errors='coerce').fillna(0)
        df['Total Assesed Value'] = pd.to_numeric(df['Total Assesed Value'], errors='coerce').fillna(0)

        # Keep only rows where Improvement Value < 10% of Total Assessed Value
        df = df[df['Improvement Value'] < (0.10 * df['Total Assesed Value'])]

        filtered_count = initial_count - len(df)
        step_time = time.time() - step_start
        print(f"✅ Removed {filtered_count} rows ({step_time:.1f}s)", flush=True)

        # Filter out institutional/public owners
        print(f"Filtering out institutional owners...", end=" ", flush=True)
        step_start = time.time()
        before_owner_filter = len(df)

        # Keywords to exclude (case-insensitive)
        exclude_keywords = [
            'county',
            'city',
            'united states',
            'duke',
            'council',
            'university',
            'board',
            'community association',
            'hoa',
            'condominium',
            'assoc',
            'school',
            'owners association',
            'townhouses',
            'homeowners',
            'owners',
            'owner',
            'airport',
            'community',
            'association',
            'department',
            'dept',
            'town of',
            'habitat',
            'ncdot',
            'rail',
            'telephone',
            'supply',
            'state of',
            'unknown',
            'medical',
            'club',
            'living',
            'trst',
            'trust',
            'irrev',
            'irrevoc',
            'cemetery',
            'cementery',
            'fire'
        ]

        # Convert Owner 1 Name and Owner 2 Name to lowercase for comparison
        df['Owner 1 Name'] = df['Owner 1 Name'].fillna('')
        df['Owner 2 Name'] = df['Owner 2 Name'].fillna('')

        owner1_lower = df['Owner 1 Name'].str.lower()
        owner2_lower = df['Owner 2 Name'].str.lower()

        # Create mask to exclude rows where EITHER Owner 1 or Owner 2 contains exclude keywords
        pattern = '|'.join(exclude_keywords)
        mask1 = ~owner1_lower.str.contains(pattern, na=False)
        mask2 = ~owner2_lower.str.contains(pattern, na=False)

        # Keep only rows where BOTH Owner 1 AND Owner 2 don't contain exclude keywords
        mask = mask1 & mask2
        df = df[mask]

        institutional_removed = before_owner_filter - len(df)
        step_time = time.time() - step_start
        print(f"✅ Removed {institutional_removed} rows ({step_time:.1f}s)", flush=True)

        # Filter out rows with missing Mailing Address or invalid formatting
        print(f"Filtering missing mailing addresses...", end=" ", flush=True)
        step_start = time.time()
        before_mailing_filter = len(df)

        # Keep only rows where Mailing Address is not empty and doesn't contain ,,, or ...
        mailing_addr = df['Mailing Address'].fillna('').str.strip()
        df = df[(mailing_addr != '') & (~mailing_addr.str.contains(',,,', na=False)) & (~mailing_addr.str.contains(r'\.\.\.', na=False))]

        mailing_removed = before_mailing_filter - len(df)
        step_time = time.time() - step_start
        print(f"✅ Removed {mailing_removed} rows ({step_time:.1f}s)", flush=True)

        # Create CSV file with date format MM.DD.YYYY
        today = datetime.now()
        date_str = today.strftime("%m.%d.%Y")
        # Extract just the county name part (remove " COUNTY" from county_name if present)
        county_name_part = county_name.upper().replace(' COUNTY', '').replace(' ', '_')
        csv_filename = f"NC_{county_name_part}_COUNTY_{date_str}.csv"
        csv_path = os.path.join(county_folder, csv_filename)

        # Fill Land Type with "Vacant" for empty values
        df['Land Type'] = df['Land Type'].fillna('Vacant')
        df['Land Type'] = df['Land Type'].replace('', 'Vacant')

        # Write CSV
        print(f"Writing CSV...", end=" ", flush=True)
        step_start = time.time()
        df.to_csv(csv_path, index=False)
        step_time = time.time() - step_start
        print(f"✅ ({step_time:.1f}s)", flush=True)

        # Get file size
        file_size_mb = os.path.getsize(csv_path) / (1024 * 1024)

        # Calculate total time
        total_time = time.time() - total_start
        total_minutes = total_time / 60

        # Prepare result
        result = {
            "status": "success",
            "county": county_name,
            "csv_file": csv_path,
            "csv_filename": csv_filename,
            "parcel_rows": len(df),
            "columns_exported": len(df.columns),
            "file_size_mb": round(file_size_mb, 1),
            "total_time_seconds": round(total_time, 1),
            "total_time_minutes": round(total_minutes, 2),
            "timestamp": datetime.now().isoformat(),
            "error": None
        }

        print(f"✅ Complete! {file_size_mb:.1f} MB exported ({total_minutes:.2f}m total)")
        print(json.dumps(result, indent=2))

        return result

    except Exception as e:
        return {
            "status": "error",
            "county": county_name,
            "csv_file": None,
            "error": str(e)
        }

if __name__ == "__main__":
    # Get county name from command line argument or input
    county_name = sys.argv[1] if len(sys.argv) > 1 else input("Enter county name: ")

    result = extract_shapefile(county_name)

    # Save result JSON
    with open("/tmp/extract_shapefile_result.json", 'w') as f:
        json.dump(result, f, indent=2)

    # Exit with appropriate code
    sys.exit(0 if result["status"] == "success" else 1)
