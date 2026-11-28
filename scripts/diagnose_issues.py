import sqlite3
import pandas as pd

conn = sqlite3.connect('data/processed/bhu_analytics.db')
cur = conn.cursor()

print("--- TOP 10 RESEARCHERS IN DATABASE ---")
df_res = pd.read_sql_query("SELECT Author_ID, Author_Name, Author_Full_Name, Primary_Department, Total_Publications, Total_Citations, H_Index FROM researchers ORDER BY Total_Publications DESC LIMIT 10", conn)
for r in df_res.to_dict(orient='records'):
    print(r)

print("\n--- HOW MANY RESEARCHERS HAVE AUTHOR_FULL_NAME POPULATED? ---")
cur.execute("SELECT COUNT(*), COUNT(Author_Full_Name), COUNT(CASE WHEN Author_Full_Name IS NOT NULL AND Author_Full_Name != '' THEN 1 END) FROM researchers")
print(cur.fetchone())

conn.close()
