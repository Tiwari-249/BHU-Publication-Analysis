import sqlite3
import re
from collections import Counter

conn = sqlite3.connect('data/processed/bhu_analytics.db')
cursor = conn.cursor()

# Get all affiliations
print("Querying affiliations...")
rows = cursor.execute("""
    SELECT Original_Record_ID, Affiliations, [Authors with affiliations]
    FROM master_publications
    WHERE Affiliations IS NOT NULL AND Affiliations != ''
""").fetchall()

print(f"Loaded {len(rows)} publication affiliations.")

# Test country detection: Scopus affiliations usually end with the country name!
# e.g., "..., India" or "..., United States" or "..., United Kingdom"
tail_countries = Counter()
all_countries = Counter()

# Sample of known countries
for pid, aff_str, auth_aff in rows:
    parts = [p.strip() for p in str(aff_str).split(';') if p.strip()]
    for p in parts:
        # Check last token after comma
        tokens = [t.strip() for t in p.split(',') if t.strip()]
        if tokens:
            last = tokens[-1]
            tail_countries[last] += 1

print("\nTop 40 most frequent tail tokens in Affiliations:")
for name, cnt in tail_countries.most_common(40):
    print(f"  {cnt:6d} : {name}")

conn.close()
