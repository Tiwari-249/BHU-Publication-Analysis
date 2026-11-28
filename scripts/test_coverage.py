import pandas as pd
import re
from collections import Counter
from dept_rules import dept_rules

f1 = 'BHU 1903-2012.csv'
f2 = 'BHU 2013-2022.csv'
f3 = 'BHU 2023-2027.csv'

print("Loading CSVs...")
df1 = pd.read_csv(f1, low_memory=False)
df2 = pd.read_csv(f2, low_memory=False)
df3 = pd.read_csv(f3, low_memory=False)

df = pd.concat([df1, df2, df3], ignore_index=True)
print(f"Total rows: {len(df)}")

compiled_rules = [(re.compile(p, re.IGNORECASE), dept, inst) for p, dept, inst in dept_rules]
bhu_kw = re.compile(r'banaras hindu university|\bbhu\b|varanasi.*india|kashi hindu vishwavidyalaya|institute of medical sciences|institute of science|institute of agricultural sciences|institute of technology.*bhu|iit.*bhu', re.IGNORECASE)

mapped_depts = Counter()
mapped_insts = Counter()
pubs_with_dept = 0
unmapped_pubs = 0

for aff_text in df['Affiliations'].dropna():
    parts = [p.strip() for p in str(aff_text).split(';')]
    found_bhu = False
    depts_in_pub = set()
    insts_in_pub = set()
    
    for p in parts:
        if bhu_kw.search(p):
            found_bhu = True
            for pat, dname, iname in compiled_rules:
                if pat.search(p):
                    depts_in_pub.add(dname)
                    insts_in_pub.add(iname)
                    break
                    
    if depts_in_pub:
        pubs_with_dept += 1
        for d in depts_in_pub:
            mapped_depts[d] += 1
        for i in insts_in_pub:
            mapped_insts[i] += 1
    else:
        unmapped_pubs += 1

print(f"\nPublications with mapped department/institute: {pubs_with_dept} of {len(df)} ({pubs_with_dept/len(df)*100:.2f}%)")
print(f"Unmapped: {unmapped_pubs} ({unmapped_pubs/len(df)*100:.2f}%)")

print("\n--- TOP 30 DEPARTMENTS ---")
for d, cnt in mapped_depts.most_common(30):
    print(f"  {cnt:5d} : {d}")

print("\n--- INSTITUTES & FACULTIES ---")
for i, cnt in mapped_insts.most_common():
    print(f"  {cnt:5d} : {i}")
