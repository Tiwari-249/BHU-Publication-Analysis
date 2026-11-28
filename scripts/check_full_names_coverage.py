import sqlite3

conn = sqlite3.connect('data/processed/bhu_analytics.db')
cur = conn.cursor()

cur.execute("SELECT COUNT(*) FROM master_publications WHERE [Author full names] IS NOT NULL AND TRIM([Author full names]) != '';")
count_full = cur.fetchone()[0]

cur.execute("SELECT COUNT(*) FROM master_publications;")
count_total = cur.fetchone()[0]

print(f"Records with 'Author full names': {count_full:,} / {count_total:,} ({count_full/count_total*100:.2f}%)")

# Check by period
cur.execute("SELECT Dataset_Period, COUNT(*), COUNT(CASE WHEN [Author full names] IS NOT NULL AND TRIM([Author full names]) != '' THEN 1 END) FROM master_publications GROUP BY Dataset_Period;")
for r in cur.fetchall():
    print(r)

conn.close()
