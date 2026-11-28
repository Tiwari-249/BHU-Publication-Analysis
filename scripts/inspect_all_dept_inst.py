import sqlite3

conn = sqlite3.connect('data/processed/bhu_analytics.db')
c = conn.cursor()

depts = c.execute("""
    SELECT Department, Institute, COUNT(DISTINCT Original_Record_ID) as PubCount
    FROM publication_departments
    GROUP BY Department, Institute
    ORDER BY PubCount DESC;
""").fetchall()

print(f"Total Department-Institute mappings: {len(depts)}")
for d in depts[:20]:
    print(f"  {d[0]} -> {d[1]} ({d[2]} pubs)")

conn.close()
