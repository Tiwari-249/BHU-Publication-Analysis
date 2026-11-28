import pandas as pd
import re

df = pd.read_csv('BHU 2013-2022.csv', nrows=20, usecols=['Title', 'Authors', 'Author(s) ID', 'Authors with affiliations', 'Affiliations'])

for i, row in df.iterrows():
    print(f"\n--- Publication {i+1} ---")
    print(f"Title: {row['Title'][:70]}")
    print(f"Authors: {row['Authors']}")
    print(f"Author IDs: {row['Author(s) ID']}")
    print(f"Authors with aff: {str(row['Authors with affiliations'])[:250]}...")
