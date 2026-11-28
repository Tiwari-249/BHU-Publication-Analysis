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

# 1. EID duplicates
eid_counts = df['EID'].value_counts()
dup_eids = eid_counts[eid_counts > 1].index.tolist()
print(f"Duplicate EIDs ({len(dup_eids)}):")
for eid in dup_eids:
    records = df[df['EID'] == eid]
    print(f"  EID: {eid}")
    for _, r in records.iterrows():
        print(f"    [{r['Original_Record_ID']}] Period: {r['Dataset_Period']} | Year: {r['Year']} | Title: {r['Title'][:60]} | DocType: {r['Document Type']}")

# 2. DOI duplicates
valid_doi = df[df['DOI'].notna() & (df['DOI'].str.strip() != '')].copy()
valid_doi['norm_doi'] = valid_doi['DOI'].str.strip().str.lower()
doi_counts = valid_doi['norm_doi'].value_counts()
dup_dois = doi_counts[doi_counts > 1].index.tolist()
print(f"\nTotal Duplicate DOIs: {len(dup_dois)} DOIs representing {valid_doi['norm_doi'].isin(dup_dois).sum()} records")

# Inspect a sample of DOI duplicates
print("Sample DOI duplicates:")
for doi in dup_dois[:5]:
    records = valid_doi[valid_doi['norm_doi'] == doi]
    print(f"  DOI: {doi}")
    for _, r in records.iterrows():
        print(f"    [{r['Original_Record_ID']}] Period: {r['Dataset_Period']} | Year: {r['Year']} | Title: {r['Title'][:60]} | DocType: {r['Document Type']}")

# Check cross-period boundary duplicates
cross_period = 0
for doi in dup_dois:
    periods = valid_doi[valid_doi['norm_doi'] == doi]['Dataset_Period'].nunique()
    if periods > 1:
        cross_period += 1
print(f"DOIs that appear across multiple periods: {cross_period} of {len(dup_dois)}")
