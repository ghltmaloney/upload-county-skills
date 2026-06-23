#!/usr/bin/env python3
"""
Organize Owner Names - Assign company names to last name columns
Moves owner names containing LLC, LTD, or CORP to Last Name columns
"""

import pandas as pd
import json
import os
import sys
import re
from datetime import datetime
import warnings

warnings.filterwarnings("ignore")

def organize_owner_names(county_name):
    """
    Organize owner names by moving company designations to last name columns

    Args:
        county_name (str): NC county name (e.g., "ALAMANCE COUNTY")

    Returns:
        dict: Result JSON with status, file path, statistics, etc.
    """
    try:
        # Setup paths
        county_folder_name = county_name.upper().replace(' ', '_')
        county_folder = os.path.join(os.path.join(os.path.expanduser("~"), "Desktop"), county_folder_name)

        # Find the CSV file (most recent)
        csv_files = [f for f in os.listdir(county_folder) if f.startswith(f"NC_{county_folder_name}") and f.endswith('.csv')]
        if not csv_files:
            return {
                "status": "error",
                "county": county_name,
                "error": f"No CSV file found in {county_folder}"
            }
        csv_path = os.path.join(county_folder, sorted(csv_files)[-1])

        # Load CSV
        print(f"📂 Loading CSV...", flush=True)
        # Read zip-like columns as text so numeric ZIPs ("29307") don't
        # round-trip through float and gain a trailing ".0".
        df = pd.read_csv(csv_path, dtype={'APN': str, 'Zip Code': str,
                                          'Mailing Zip Code': str, 'tags': str})
        print(f"✅ Loaded {len(df)} parcels", flush=True)

        # Company designations to check (lowercase)
        county_part = county_name.split()[0].lower()
        company_designations = ['llc', 'ltd', 'corp', 'partnership', 'trust', 'family', 'brothers', 'propert', 'inc', 'church', 'liv ', '&', 'revoc', 'group', '/', 'minist', 'hous', 'invest', county_part, 'construct', 'partne', 'holdin', 'concret', 'united', 'christ', ' and ', 'member', 'comp', 'apart', 'home', 'real', 'lp', 'heir', ' tr', ' rev', 'develop', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9', ' co ', 'founda', 'preser', 'street', 'catholic', 'baptist', 'solut', ' tel ', 'servi', 'presby', 'nation', 'evange', 'profess', 'dist', ':', 'commun', 'stora', 'inv', 'apost', ' the ']

        # Clear/normalize the name-part columns to string dtype so string
        # assignments below don't fail when the CSV read them as float (empty).
        for _c in ['Owner 1 Last Name', 'Owner 2 Last Name',
                   'Owner 1 First Name', 'Owner 2 First Name']:
            df[_c] = ''
        for _c in ['Owner 1 Name', 'Owner 2 Name']:
            if _c in df.columns:
                df[_c] = df[_c].fillna('').astype(str).replace('nan', '')

        # First pass: Clean ALL owner names (remove unwanted terms, save back to same column)
        print(f"🏢 Cleaning owner names...", flush=True)
        for i in range(len(df)):
            # Clean Owner 1 Name
            owner1_name = df.loc[df.index[i], 'Owner 1 Name']
            if owner1_name and pd.notna(owner1_name):
                cleaned_name = str(owner1_name).lower().replace("heirs", "").replace("etal", "").replace("et al", "").replace("life estate", "").replace("life est", "").replace("l estate", "").replace("state", "").replace("etux", "").replace(" and", "").replace("life", "").replace("lf", "").replace("lfe", "").replace("est", "").replace("custodian", "").strip().upper()
                df.at[df.index[i], 'Owner 1 Name'] = cleaned_name

            # Clean Owner 2 Name
            owner2_name = df.loc[df.index[i], 'Owner 2 Name']
            if owner2_name and pd.notna(owner2_name):
                cleaned_name = str(owner2_name).lower().replace("heirs", "").replace("etal", "").replace("et al", "").replace("life estate", "").replace("life est", "").replace("l estate", "").replace("state", "").replace("etux", "").replace(" and", "").replace("life", "").replace("lf", "").replace("lfe", "").replace("est", "").replace("custodian", "").strip().upper()
                df.at[df.index[i], 'Owner 2 Name'] = cleaned_name

        # Second pass: For names with company designations, copy to Last Name column
        print(f"🏢 Assigning company names to Last Name columns...", flush=True)
        owner1_processed = 0
        owner2_processed = 0

        for i in range(len(df)):
            apn_str = str(df.loc[df.index[i], 'APN'])

            # Check Owner 1 Name for company designation
            owner1_name = df.loc[df.index[i], 'Owner 1 Name']
            if owner1_name and pd.notna(owner1_name):
                owner1_str = str(owner1_name).lower().strip()
                has_designation = any(designation in owner1_str for designation in company_designations)
                if has_designation:
                    df.at[df.index[i], 'Owner 1 Last Name'] = str(owner1_name)
                    owner1_processed += 1

            # Check Owner 2 Name for company designation
            owner2_name = df.loc[df.index[i], 'Owner 2 Name']
            if owner2_name and pd.notna(owner2_name):
                owner2_str = str(owner2_name).lower().strip()
                has_designation = any(designation in owner2_str for designation in company_designations)
                if has_designation:
                    df.at[df.index[i], 'Owner 2 Last Name'] = str(owner2_name)
                    owner2_processed += 1

            # Print every 100 rows processed
            if (i + 1) % 100 == 0:
                owner1_val = df.loc[df.index[i], 'Owner 1 Name']
                owner1_last = df.loc[df.index[i], 'Owner 1 Last Name']
                print(f"  APN: {apn_str}, Owner1: {owner1_val} -> Last Name: {owner1_last}", flush=True)

        # Third pass: For owner names without last names assigned, split name into last and first
        print(f"🏢 Splitting individual names (last/first)...", flush=True)
        for i in range(len(df)):
            # Process Owner 1
            if not df.loc[df.index[i], 'Owner 1 Last Name'] or str(df.loc[df.index[i], 'Owner 1 Last Name']).strip() == '':
                owner1_name = df.loc[df.index[i], 'Owner 1 Name']
                if owner1_name and pd.notna(owner1_name):
                    parts = str(owner1_name).strip().split()
                    if len(parts) > 0:
                        df.at[df.index[i], 'Owner 1 Last Name'] = parts[0]
                    if len(parts) > 1:
                        df.at[df.index[i], 'Owner 1 First Name'] = ' '.join(parts[1:])

            # Process Owner 2
            if not df.loc[df.index[i], 'Owner 2 Last Name'] or str(df.loc[df.index[i], 'Owner 2 Last Name']).strip() == '':
                owner2_name = df.loc[df.index[i], 'Owner 2 Name']
                if owner2_name and pd.notna(owner2_name):
                    parts = str(owner2_name).strip().split()
                    if len(parts) > 0:
                        df.at[df.index[i], 'Owner 2 Last Name'] = parts[0]
                    if len(parts) > 1:
                        df.at[df.index[i], 'Owner 2 First Name'] = ' '.join(parts[1:])

        # Apply Title Case to all text columns before export (except State which should stay uppercase)
        print(f"📝 Formatting text columns to Title Case...", flush=True)
        text_columns = [
            'Address', 'City', 'Mailing Address', 'Mailing City',
            'Full Owner Name', 'Owner 1 Name', 'Owner 1 First Name', 'Owner 1 Last Name',
            'Owner 2 Name', 'Owner 2 First Name', 'Owner 2 Last Name',
            'Full Mailing Address', 'Full Address', 'County', 'Land Type'
        ]

        for col in text_columns:
            if col in df.columns:
                df[col] = df[col].apply(lambda x: str(x).title() if pd.notna(x) and str(x).strip() else x)

        # Keep State and Mailing State uppercase (NC, SC, etc.)
        for col in ['State', 'Mailing State']:
            if col in df.columns:
                df[col] = df[col].apply(lambda x: str(x).upper() if pd.notna(x) and str(x).strip() else x)

        # Save updated CSV
        print(f"💾 Saving updated CSV...", flush=True)
        df.to_csv(csv_path, index=False)
        print(f"✅ Assigned {owner1_processed} to Owner 1 Last Name, {owner2_processed} to Owner 2 Last Name", flush=True)

        # Prepare result
        result = {
            "status": "success",
            "county": county_name,
            "csv_file": csv_path,
            "total_parcels": int(len(df)),
            "owner1_processed": int(owner1_processed),
            "owner2_processed": int(owner2_processed),
            "timestamp": datetime.now().isoformat(),
            "error": None
        }

        print(f"✅ Complete!")
        print(json.dumps(result, indent=2))

        return result

    except Exception as e:
        return {
            "status": "error",
            "county": county_name,
            "error": str(e)
        }

if __name__ == "__main__":
    county_name = sys.argv[1] if len(sys.argv) > 1 else input("Enter county name: ")

    result = organize_owner_names(county_name)

    # Save result JSON
    with open("/tmp/organize_owner_names_result.json", 'w') as f:
        json.dump(result, f, indent=2)

    sys.exit(0 if result["status"] == "success" else 1)
