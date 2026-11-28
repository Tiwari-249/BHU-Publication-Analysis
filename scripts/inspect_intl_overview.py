import sqlite3
import json

conn = sqlite3.connect('data/processed/bhu_analytics.db')
c = conn.cursor()

# 1. International Collaborative Publications (distinct publications with at least 1 international country)
intl_pubs_count = c.execute("""
    SELECT COUNT(DISTINCT Original_Record_ID) 
    FROM publication_countries 
    WHERE Is_International = 1;
""").fetchone()[0]

# 2. Total collaborating countries (excluding India)
countries_count = c.execute("""
    SELECT COUNT(DISTINCT Country_Name) 
    FROM publication_countries 
    WHERE Is_International = 1;
""").fetchone()[0]

# 3. Top countries
top_countries = c.execute("""
    SELECT Country_Name, Country_Code, Geographical_Region, 
           Collaborative_Publications, Total_Citations, Average_Citations, Percentage_Contribution
    FROM country_collaboration_stats
    ORDER BY Collaborative_Publications DESC
    LIMIT 15;
""").fetchall()

# 4. Total international institutions
with open('data/processed/international_collaboration.json', 'r', encoding='utf-8') as f:
    intl_json = json.load(f)

summary = intl_json.get('summary', {})
print("International Summary from JSON:", summary)
print(f"Verified from DB: International Pubs = {intl_pubs_count}, Countries = {countries_count}")
print("\nTop 10 Collaborating Countries:")
for r in top_countries[:10]:
    print(f"  {r[0]} ({r[1]}): {r[3]} pubs ({r[6]}%), {r[4]} citations, {r[5]} avg cits")

conn.close()
