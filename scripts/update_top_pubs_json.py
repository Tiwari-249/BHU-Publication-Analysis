import sqlite3
import json

conn = sqlite3.connect('data/processed/bhu_analytics.db')
cur = conn.cursor()

# Query top 50 publications with clean full names
rows = cur.execute("""
    SELECT Original_Record_ID, Title, 
           COALESCE(Clean_Author_Full_Names, Authors) as Authors,
           [Source title] as Journal, Publication_Year as Year,
           Cited_By_Num as Citations, Clean_DOI as DOI,
           Mapped_Departments as Departments, [Document Type] as Document_Type
    FROM master_publications
    ORDER BY Cited_By_Num DESC
    LIMIT 50;
""").fetchall()

cols = ['Original_Record_ID', 'Title', 'Authors', 'Journal', 'Year', 'Citations', 'DOI', 'Departments', 'Document_Type']
top_pubs = [dict(zip(cols, r)) for r in rows]

with open('data/processed/dashboard_aggregates.json', 'r', encoding='utf-8') as f:
    d = json.load(f)

d['top_publications'] = top_pubs

with open('data/processed/dashboard_aggregates.json', 'w', encoding='utf-8') as f:
    json.dump(d, f, indent=2)

print("Updated dashboard_aggregates.json with clean full names for top_publications.")
conn.close()
