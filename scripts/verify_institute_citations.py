import sqlite3

conn = sqlite3.connect('data/processed/bhu_analytics.db')
c = conn.cursor()

# Query distinct publications per institute, sum citations without double counting within the same institute
query = """
SELECT 
    pi.Institute,
    COUNT(DISTINCT mp.Original_Record_ID) as Total_Publications,
    SUM(mp.Cited_By_Num) as Total_Citations,
    ROUND(AVG(mp.Cited_By_Num), 2) as Avg_Citations
FROM publication_institutes pi
JOIN master_publications mp ON pi.Original_Record_ID = mp.Original_Record_ID
WHERE pi.Institute IS NOT NULL AND pi.Institute != ''
GROUP BY pi.Institute
ORDER BY Total_Citations DESC;
"""

rows = c.execute(query).fetchall()
print(f"Total Institutes found in publication_institutes: {len(rows)}")
for r in rows:
    print(f"Institute: {r[0]}")
    print(f"  Total Publications: {r[1]:,}")
    print(f"  Total Citations: {r[2]:,}")
    print(f"  Avg Citations: {r[3]}")
    print()

conn.close()
