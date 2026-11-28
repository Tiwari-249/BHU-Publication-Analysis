import sqlite3
import re
from collections import Counter

conn = sqlite3.connect('data/processed/bhu_analytics.db')
cursor = conn.cursor()

rows = cursor.execute("""
    SELECT Original_Record_ID, Affiliations
    FROM master_publications
    WHERE Affiliations IS NOT NULL AND Affiliations != ''
""").fetchall()

bhu_patterns = [
    r'banaras hindu university', r'benares hindu university', r'benaras hindu university',
    r'bananas hindu university', r'\bbhu\b', r'b\.h\.u\.', r'b\. h\. u\.',
    r'kashi hindu vishwavidyalaya', r'institute of medical sciences.*varanasi',
    r'institute of science.*varanasi', r'institute of agricultural sciences.*varanasi'
]
bhu_regex = re.compile('|'.join(bhu_patterns), re.IGNORECASE)

indian_inst_counter = Counter()
sample_affils = []

for pid, aff_str in rows:
    parts = [p.strip() for p in str(aff_str).split(';') if p.strip()]
    for p in parts:
        # Check if India
        if re.search(r'\bindia\b', p, re.IGNORECASE):
            # Check if NOT BHU
            if not bhu_regex.search(p):
                # Split by comma
                tokens = [t.strip() for t in p.split(',') if t.strip()]
                if len(tokens) >= 2:
                    # Look for university / institute / college / centre / lab
                    inst_token = None
                    for t in tokens:
                        if re.search(r'university|institute|college|centre|center|laboratory|laboratories|academy|school of|iit|nit|aiims|csir|icar|icmr|drdo|iisc|iiser|tifr|bhabha|pgimer|jnu|du|amu|bhu|jadavpur|calcutta|delhi|bombay|madras|roorkee|kharagpur|kanpur|guwahati', t, re.IGNORECASE):
                            inst_token = t
                            break
                    if inst_token:
                        clean_inst = re.sub(r'\s+', ' ', inst_token).strip()
                        indian_inst_counter[clean_inst] += 1
                        if len(sample_affils) < 15:
                            sample_affils.append((clean_inst, p))

print(f"Total non-BHU Indian institutional mentions: {sum(indian_inst_counter.values())}")
print(f"Total unique non-BHU Indian institution strings: {len(indian_inst_counter)}")

print("\nTop 40 most frequent Indian institutions/organizations:")
for name, cnt in indian_inst_counter.most_common(40):
    print(f"  {cnt:5d} : {name}")

print("\nSample Affiliations:")
for name, full in sample_affils[:8]:
    print(f"  [{name}] -> {full}")

conn.close()
