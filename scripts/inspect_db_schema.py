import sqlite3
import json

conn = sqlite3.connect('data/processed/bhu_analytics.db')
cursor = conn.cursor()

tables = cursor.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()
print("Tables in bhu_analytics.db:", [t[0] for t in tables])

cols = cursor.execute("PRAGMA table_info(master_publications);").fetchall()
print("\nColumns of master_publications:")
for c in cols:
    print(f"  {c[1]} ({c[2]})")

# Check doc types
doc_types = cursor.execute("SELECT [Document Type], COUNT(*) FROM master_publications GROUP BY [Document Type] ORDER BY COUNT(*) DESC;").fetchall()
print("\nDocument Types in master_publications:")
for dt in doc_types:
    print(f"  {dt[0]}: {dt[1]}")

# Check Open Access categories
oa_types = cursor.execute("SELECT [Open Access], COUNT(*) FROM master_publications GROUP BY [Open Access] ORDER BY COUNT(*) DESC LIMIT 10;").fetchall()
print("\nOpen Access categories:")
for oa in oa_types:
    print(f"  {oa[0]}: {oa[1]}")

# Check Citation tiers or distribution by year
print("\nChecking if citations can be categorized by citation tier or doc type or collaboration...")
