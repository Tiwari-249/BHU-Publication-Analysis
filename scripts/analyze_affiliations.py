import pandas as pd
import re
from collections import Counter

f1 = 'BHU 1903-2012.csv'
f2 = 'BHU 2013-2022.csv'
f3 = 'BHU 2023-2027.csv'

print("Loading CSVs for affiliation analysis...")
df = pd.concat([
    pd.read_csv(f1, usecols=['Affiliations', 'Authors with affiliations'], low_memory=False),
    pd.read_csv(f2, usecols=['Affiliations', 'Authors with affiliations'], low_memory=False),
    pd.read_csv(f3, usecols=['Affiliations', 'Authors with affiliations'], low_memory=False)
], ignore_index=True)

print(f"Total rows: {len(df)}")

# Extract all segments from Affiliations
bhu_patterns = [
    r'banaras hindu university', r'\bbhu\b', r'varanasi', r'kashi hindu vishwavidyalaya',
    r'institute of medical sciences', r'institute of science', r'institute of agricultural sciences',
    r'institute of technology.*bhu', r'iit.*bhu'
]
bhu_regex = re.compile('|'.join(bhu_patterns), re.IGNORECASE)

dept_counter = Counter()
inst_counter = Counter()
raw_dept_strings = Counter()

# Sample of affiliations
for aff_text in df['Affiliations'].dropna():
    parts = [p.strip() for p in str(aff_text).split(';')]
    for p in parts:
        if bhu_regex.search(p):
            # Check for department
            dept_matches = re.findall(r'(Department of [^,]+|Dept\. of [^,]+|Centre for [^,]+|Centre of [^,]+|School of [^,]+|Faculty of [^,]+|Institute of [^,]+|College of [^,]+|Division of [^,]+|Unit of [^,]+|Laboratory of [^,]+)', p, re.IGNORECASE)
            for dm in dept_matches:
                clean_dm = re.sub(r'\s+', ' ', dm).strip()
                raw_dept_strings[clean_dm] += 1

print(f"\nTotal unique organizational phrases identified: {len(raw_dept_strings)}")
print("\nTop 50 most frequent organizational phrases:")
for name, cnt in raw_dept_strings.most_common(50):
    print(f"  {cnt:5d} : {name}")
