import os
import sys
import re
import sqlite3
import pandas as pd
import numpy as np

print("=" * 70)
print("PHASE 1 & 2: DATASET INSPECTION, VERIFICATION & CONSOLIDATION")
print("=" * 70)

raw_files = {
    '1903-2012': 'BHU 1903-2012.csv',
    '2013-2022': 'BHU 2013-2022.csv',
    '2023-2027': 'BHU 2023-2027.csv'
}

# Verify files exist
for period, fname in raw_files.items():
    if not os.path.exists(fname):
        raise FileNotFoundError(f"Source file {fname} not found!")

# Load and count
dfs = []
counts = {}

for period, fname in raw_files.items():
    print(f"Loading {fname} ({period})...")
    df = pd.read_csv(fname, low_memory=False)
    counts[period] = len(df)
    print(f"  -> Imported {len(df):,} records, {len(df.columns)} columns")
    df['Dataset_Period'] = period
    df['Source_Dataset'] = fname
    dfs.append(df)

total_imported = sum(counts.values())
print(f"\nReconciliation of Source Datasets:")
print(f"  Dataset 1 (1903-2012): {counts['1903-2012']:,} records")
print(f"  Dataset 2 (2013-2022): {counts['2013-2022']:,} records")
print(f"  Dataset 3 (2023-2027): {counts['2023-2027']:,} records")
print(f"  Total Data Records Imported: {total_imported:,}")
print(f"  Excel Row Baseline (1 Header + 48,676 Data Rows): 48,677 lines")

# Combine datasets
print("\nConsolidating into master DataFrame...")
master_df = pd.concat(dfs, ignore_index=True)
assert len(master_df) == total_imported, "Record count mismatch during concatenation!"

# Assign Original_Record_ID
master_df['Original_Record_ID'] = [f"BHU_REC_{i+1:05d}" for i in range(len(master_df))]

# Clean publication year
def parse_year(val):
    if pd.isna(val):
        return None
    val_str = str(val).strip()
    match = re.search(r'\b(19\d\d|20\d\d)\b', val_str)
    if match:
        return int(match.group(1))
    try:
        return int(float(val_str))
    except (ValueError, TypeError):
        return None

master_df['Publication_Year'] = master_df['Year'].apply(parse_year)

# Titles
master_df['Original_Publication_Title'] = master_df['Title'].fillna('').astype(str)

def standardize_title(t):
    if not t:
        return ""
    t_clean = str(t).lower().strip()
    t_clean = re.sub(r'[^a-z0-9]', '', t_clean)
    return t_clean

master_df['Standardised_Publication_Title'] = master_df['Original_Publication_Title'].apply(standardize_title)

# Clean DOIs and EIDs
master_df['Clean_DOI'] = master_df['DOI'].fillna('').astype(str).str.strip().str.lower()
master_df['Clean_EID'] = master_df['EID'].fillna('').astype(str).str.strip()

# Deduplication identification
print("\nExecuting multi-criteria duplicate detection...")
dup_group_id = [''] * len(master_df)
dup_status = ['Unique'] * len(master_df)
dup_reason = ['None'] * len(master_df)

gid_counter = 1

# Criterion 1: Scopus EID exact match
eid_groups = master_df[master_df['Clean_EID'] != ''].groupby('Clean_EID').groups
for eid, idxs in eid_groups.items():
    if len(idxs) > 1:
        gid = f"DUP_GRP_{gid_counter:04d}"
        gid_counter += 1
        for idx in idxs:
            dup_group_id[idx] = gid
            dup_status[idx] = 'Verified_Duplicate'
            dup_reason[idx] = f"Exact Scopus EID match ({eid})"

# Criterion 2: Same non-empty DOI AND standardized title match (>10 chars)
doi_title_groups = master_df[master_df['Clean_DOI'] != ''].groupby(['Clean_DOI', 'Standardised_Publication_Title']).groups
for (doi, stitle), idxs in doi_title_groups.items():
    if len(idxs) > 1 and len(stitle) > 10:
        existing_gids = set(dup_group_id[idx] for idx in idxs if dup_group_id[idx] != '')
        if existing_gids:
            gid = list(existing_gids)[0]
        else:
            gid = f"DUP_GRP_{gid_counter:04d}"
            gid_counter += 1
        for idx in idxs:
            dup_group_id[idx] = gid
            dup_status[idx] = 'Verified_Duplicate'
            if dup_reason[idx] == 'None':
                dup_reason[idx] = f"Exact DOI ({doi}) and Title match"

# Criterion 3: Standardized title (>25 chars) + Publication Year + First Author match
first_authors = master_df['Authors'].fillna('').apply(lambda x: re.sub(r'[^a-z]', '', str(x).split(';')[0].lower())[:15])
master_df['temp_first_auth'] = first_authors

title_yr_auth_groups = master_df[master_df['Standardised_Publication_Title'].str.len() > 25].groupby(['Standardised_Publication_Title', 'Publication_Year', 'temp_first_auth']).groups
for (stitle, yr, f_auth), idxs in title_yr_auth_groups.items():
    if len(idxs) > 1 and len(f_auth) >= 3:
        existing_gids = set(dup_group_id[idx] for idx in idxs if dup_group_id[idx] != '')
        if existing_gids:
            gid = list(existing_gids)[0]
        else:
            gid = f"DUP_GRP_{gid_counter:04d}"
            gid_counter += 1
        for idx in idxs:
            dup_group_id[idx] = gid
            dup_status[idx] = 'Verified_Duplicate'
            if dup_reason[idx] == 'None':
                dup_reason[idx] = f"Exact Title, Year ({yr}) and Author ({f_auth}) match"

master_df.drop(columns=['temp_first_auth'], inplace=True)

# Assign Primary vs Secondary within duplicate groups
master_df['Duplicate_Group_ID'] = dup_group_id
master_df['Duplicate_Status'] = dup_status
master_df['Duplicate_Reason'] = dup_reason

unique_gids = sorted(list(set(g for g in dup_group_id if g != '')))
for gid in unique_gids:
    idxs = master_df[master_df['Duplicate_Group_ID'] == gid].index.tolist()
    # Choose primary representative: prefer one with DOI, highest citations, or most complete metadata
    best_idx = idxs[0]
    best_score = -1
    for idx in idxs:
        score = 0
        if master_df.at[idx, 'Clean_DOI']: score += 10
        if str(master_df.at[idx, 'Abstract']).strip() not in ['', 'nan', '[No abstract available]']: score += 5
        if str(master_df.at[idx, 'Affiliations']).strip() not in ['', 'nan']: score += 5
        try:
            cit = float(master_df.at[idx, 'Cited by'])
            if not np.isnan(cit): score += cit * 0.01
        except:
            pass
        if score > best_score:
            best_score = score
            best_idx = idx
            
    master_df.at[best_idx, 'Duplicate_Status'] = 'Duplicate_Primary'
    for idx in idxs:
        if idx != best_idx:
            master_df.at[idx, 'Duplicate_Status'] = 'Duplicate_Secondary'

# Metadata Completeness Status
def assess_completeness(row):
    score = 0
    total = 5
    # 1. DOI
    if row['Clean_DOI'] != '': score += 1
    # 2. Abstract
    ab = str(row['Abstract']).strip()
    if ab and ab != 'nan' and ab != '[No abstract available]': score += 1
    # 3. Affiliations
    aff = str(row['Affiliations']).strip()
    if aff and aff != 'nan': score += 1
    # 4. Author IDs
    aids = str(row['Author(s) ID']).strip()
    if aids and aids != 'nan': score += 1
    # 5. Publication Year
    if pd.notna(row['Publication_Year']): score += 1
    
    if score == 5:
        return 'Complete (5/5)'
    elif score >= 3:
        return f'Substantial ({score}/5)'
    else:
        return f'Partial ({score}/5)'

print("Computing Metadata Completeness Status...")
master_df['Metadata_Completeness_Status'] = master_df.apply(assess_completeness, axis=1)

# Summary counts
status_counts = master_df['Duplicate_Status'].value_counts()
print("\nDuplicate Status Breakdown:")
for st, cnt in status_counts.items():
    print(f"  {st:20s}: {cnt:,}")

unique_pubs_count = len(master_df[master_df['Duplicate_Status'].isin(['Unique', 'Duplicate_Primary'])])
print(f"\nFinal Consolidated Metrics:")
print(f"  Total Master Records (Preserved 100%): {len(master_df):,}")
print(f"  Verified Unique Publications:          {unique_pubs_count:,}")
print(f"  Total Duplicate Records (Secondary):   {len(master_df) - unique_pubs_count:,}")
print(f"  Total Duplicate Groups:                {len(unique_gids):,}")

# Clean Cited by to numeric
master_df['Cited_By_Num'] = pd.to_numeric(master_df['Cited by'], errors='coerce').fillna(0).astype(int)

# Save Master Dataset
out_csv = os.path.join('data', 'processed', 'BHU_Scopus_Master_48677.csv')
print(f"\nSaving master consolidated dataset to {out_csv}...")
master_df.to_csv(out_csv, index=False, encoding='utf-8')
print(f"Successfully saved {out_csv} ({os.path.getsize(out_csv)/(1024*1024):.1f} MB)")

# Initialize SQLite database
db_path = os.path.join('data', 'processed', 'bhu_analytics.db')
print(f"\nInitializing SQLite database {db_path}...")
conn = sqlite3.connect(db_path)

# Write master_publications table
print("Writing 'master_publications' table to SQLite...")
master_df.to_sql('master_publications', conn, if_exists='replace', index=False)

# Create indexes for fast querying
cursor = conn.cursor()
print("Creating database indexes on key fields...")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_pub_id ON master_publications (Original_Record_ID);")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_pub_year ON master_publications (Publication_Year);")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_pub_period ON master_publications (Dataset_Period);")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_pub_dup_status ON master_publications (Duplicate_Status);")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_pub_clean_eid ON master_publications (Clean_EID);")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_pub_clean_doi ON master_publications (Clean_DOI);")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_pub_cited ON master_publications (Cited_By_Num);")
conn.commit()
conn.close()

print("\nPhase 1 & 2 Completed Successfully!")
