import pandas as pd
import numpy as np
import re

f1 = 'BHU 1903-2012.csv'
f2 = 'BHU 2013-2022.csv'
f3 = 'BHU 2023-2027.csv'

print("Loading CSV files...")
df1 = pd.read_csv(f1, low_memory=False)
df2 = pd.read_csv(f2, low_memory=False)
df3 = pd.read_csv(f3, low_memory=False)

df1['period'] = '1903-2012'
df2['period'] = '2013-2022'
df3['period'] = '2023-2027'

df = pd.concat([df1, df2, df3], ignore_index=True)
total_records = len(df)
print(f"Total combined records: {total_records}")

# Check EIDs
eids = df['EID'].dropna().astype(str).str.strip()
print(f"Total EIDs present: {len(eids)}, unique EIDs: {eids.nunique()}, duplicate EID records: {len(eids) - eids.nunique()}")

# Check DOIs
dois = df['DOI'].dropna().astype(str).str.strip().str.lower()
print(f"Total DOIs present: {len(dois)}, unique DOIs: {dois.nunique()}, duplicate DOI records: {len(dois) - dois.nunique()}")

# Check missing metadata
missing_doi = df['DOI'].isna().sum()
missing_abstract = df['Abstract'].isna().sum() + (df['Abstract'].astype(str).str.strip() == '[No abstract available]').sum()
missing_affil = df['Affiliations'].isna().sum()
missing_year = df['Year'].isna().sum()
missing_authors = df['Authors'].isna().sum() + (df['Authors'].astype(str).str.strip() == '[No author name available]').sum()

print("\nMissing Metadata Summary:")
print(f"  Missing DOI: {missing_doi} ({missing_doi/total_records*100:.2f}%)")
print(f"  Missing Abstract (or '[No abstract available]'): {missing_abstract} ({missing_abstract/total_records*100:.2f}%)")
print(f"  Missing Affiliations: {missing_affil} ({missing_affil/total_records*100:.2f}%)")
print(f"  Missing Year: {missing_year} ({missing_year/total_records*100:.2f}%)")
print(f"  Missing Authors: {missing_authors} ({missing_authors/total_records*100:.2f}%)")

# Title normalization
def norm_title(t):
    if pd.isna(t):
        return ""
    t = str(t).lower()
    return re.sub(r'[^a-z0-9]', '', t)

norm_titles = df['Title'].apply(norm_title)
valid_titles = norm_titles[norm_titles != ""]
print(f"\nTitles: valid {len(valid_titles)}, unique {valid_titles.nunique()}, duplicate title records {len(valid_titles) - valid_titles.nunique()}")

# Citations
citations = pd.to_numeric(df['Cited by'], errors='coerce').fillna(0)
zero_cit = (citations == 0).sum()
print(f"\nCitations: Total citations = {citations.sum():,.0f}, max = {citations.max():,.0f}, zero citation pubs = {zero_cit} ({zero_cit/total_records*100:.2f}%)")
