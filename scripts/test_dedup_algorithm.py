import pandas as pd
import numpy as np
import re

f1 = 'BHU 1903-2012.csv'
f2 = 'BHU 2013-2022.csv'
f3 = 'BHU 2023-2027.csv'

df1 = pd.read_csv(f1, low_memory=False)
df2 = pd.read_csv(f2, low_memory=False)
df3 = pd.read_csv(f3, low_memory=False)

df1['Source_Dataset'] = 'BHU 1903-2012.csv'
df2['Source_Dataset'] = 'BHU 2013-2022.csv'
df3['Source_Dataset'] = 'BHU 2023-2027.csv'

df1['Dataset_Period'] = '1903-2012'
df2['Dataset_Period'] = '2013-2022'
df3['Dataset_Period'] = '2023-2027'

df = pd.concat([df1, df2, df3], ignore_index=True)
df['Original_Record_ID'] = [f"BHU_REC_{i+1:05d}" for i in range(len(df))]

def clean_title(t):
    if pd.isna(t):
        return ""
    t = str(t).lower().strip()
    return re.sub(r'[^a-z0-9]', '', t)

df['clean_title'] = df['Title'].apply(clean_title)
df['clean_doi'] = df['DOI'].fillna('').astype(str).str.strip().str.lower()
df['first_author'] = df['Authors'].fillna('').apply(lambda x: str(x).split(';')[0].strip().lower())

# Criteria for Verified Duplicate:
# 1. EID duplicate (identical Scopus record)
# 2. Same non-empty DOI AND clean_title length > 10 AND clean_title identical
# 3. Same clean_title (length > 25) AND same Year AND same first_author (length > 3)

# Grouping
groups = {}
dup_status = ['Unique'] * len(df)
dup_group_id = [''] * len(df)
dup_reason = ['None'] * len(df)

# Check 1: EID
eid_groups = df.groupby('EID').groups
gid_counter = 1

for eid, indices in eid_groups.items():
    if len(indices) > 1 and eid:
        gid = f"DUP_GRP_{gid_counter:04d}"
        gid_counter += 1
        for idx in indices:
            dup_group_id[idx] = gid
            dup_status[idx] = 'Verified_Duplicate'
            dup_reason[idx] = f"Exact EID match ({eid})"

# Check 2: Same non-empty DOI and same clean_title
doi_title_groups = df[df['clean_doi'] != ''].groupby(['clean_doi', 'clean_title']).groups
for (doi, ctitle), indices in doi_title_groups.items():
    if len(indices) > 1 and len(ctitle) > 10:
        # Check if already grouped
        existing_gids = set(dup_group_id[idx] for idx in indices if dup_group_id[idx] != '')
        if existing_gids:
            gid = list(existing_gids)[0]
        else:
            gid = f"DUP_GRP_{gid_counter:04d}"
            gid_counter += 1
        for idx in indices:
            dup_group_id[idx] = gid
            dup_status[idx] = 'Verified_Duplicate'
            if dup_reason[idx] == 'None':
                dup_reason[idx] = f"Exact DOI and Title match ({doi})"

# Check 3: Same clean title (>25 chars) and same Year and same first_author (>3 chars)
title_yr_auth_groups = df[df['clean_title'].str.len() > 25].groupby(['clean_title', 'Year', 'first_author']).groups
for (ctitle, yr, f_auth), indices in title_yr_auth_groups.items():
    if len(indices) > 1 and len(f_auth) > 3:
        existing_gids = set(dup_group_id[idx] for idx in indices if dup_group_id[idx] != '')
        if existing_gids:
            gid = list(existing_gids)[0]
        else:
            gid = f"DUP_GRP_{gid_counter:04d}"
            gid_counter += 1
        for idx in indices:
            dup_group_id[idx] = gid
            dup_status[idx] = 'Verified_Duplicate'
            if dup_reason[idx] == 'None':
                dup_reason[idx] = f"Exact Title, Year ({yr}) and Author ({f_auth}) match"

df['Duplicate_Status'] = dup_status
df['Duplicate_Group_ID'] = dup_group_id
df['Duplicate_Reason'] = dup_reason

# For each duplicate group, mark the first record as Primary and others as Secondary
for gid in set(dup_group_id):
    if gid != '':
        idxs = df[df['Duplicate_Group_ID'] == gid].index.tolist()
        df.loc[idxs[0], 'Duplicate_Status'] = 'Duplicate_Primary'
        for idx in idxs[1:]:
            df.loc[idx, 'Duplicate_Status'] = 'Duplicate_Secondary'

print(f"Total Duplicate Groups: {gid_counter - 1}")
print("Status breakdown:")
print(df['Duplicate_Status'].value_counts())

verified_unique_count = len(df[df['Duplicate_Status'].isin(['Unique', 'Duplicate_Primary'])])
print(f"\nVerified Unique Publications count: {verified_unique_count}")
print(f"Original Records: {len(df)}")
print(f"Duplicates (Secondary): {(df['Duplicate_Status'] == 'Duplicate_Secondary').sum()}")
