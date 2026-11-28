import sqlite3

conn = sqlite3.connect('data/processed/bhu_analytics.db')
c = conn.cursor()
cols = [r[1] for r in c.execute("PRAGMA table_info(master_publications);").fetchall()]
print("All columns in master_publications:")
for col in cols:
    print(" -", col)
conn.close()
