import sqlite3

conn = sqlite3.connect('data/processed/bhu_analytics.db')
c = conn.cursor()

years = c.execute("""
    SELECT Publication_Year, COUNT(*), SUM(Cited_By_Num)
    FROM master_publications
    GROUP BY Publication_Year
    ORDER BY Publication_Year ASC;
""").fetchall()

print(f"Total distinct years: {len(years)}")
print("First 10 years:", years[:10])
print("Last 10 years:", years[-10:])

null_years = c.execute("SELECT COUNT(*) FROM master_publications WHERE Publication_Year IS NULL OR Publication_Year = '';").fetchone()[0]
print("Null/Missing publication years:", null_years)

conn.close()
