import sqlite3
import pandas as pd
import re

conn = sqlite3.connect('data/processed/bhu_analytics.db')

df = pd.read_sql_query("SELECT Original_Record_ID, Authors, [Author full names] FROM master_publications LIMIT 10", conn)

def format_author_full_names(raw):
    if not raw or pd.isna(raw):
        return ""
    # Sample raw: "Mehrotra, Sanjana (36437533200); Fakiola, Michaela (8601763300)"
    parts = str(raw).split(';')
    names = []
    for p in parts:
        # remove (ID)
        cleaned = re.sub(r'\s*\(\d+\)\s*', '', p).strip()
        if cleaned:
            # If "Lastname, Firstname", we can format as "Firstname Lastname" or keep "Lastname, Firstname"
            if ',' in cleaned:
                subparts = [sp.strip() for sp in cleaned.split(',', 1)]
                if len(subparts) == 2 and subparts[1]:
                    formatted = f"{subparts[1]} {subparts[0]}"
                else:
                    formatted = cleaned
            else:
                formatted = cleaned
            names.append(formatted)
    return "; ".join(names)

for idx, r in df.iterrows():
    print("RAW:", r['Author full names'])
    print("CLEANED FULL NAMES:", format_author_full_names(r['Author full names']))
    print("-" * 50)

conn.close()
