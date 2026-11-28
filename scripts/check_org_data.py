import sqlite3
import pandas as pd
import json

conn = sqlite3.connect('data/processed/bhu_analytics.db')

# Institutional total
total_pubs = pd.read_sql("SELECT COUNT(*) as n, SUM([Cited by]) as cits FROM master_publications;", conn)
print("Total master publications:", total_pubs.iloc[0]['n'], "Total Citations:", total_pubs.iloc[0]['cits'])

# Check departments
dept_df = pd.read_sql("""
SELECT 
    pd.Department,
    pd.Institute,
    COUNT(DISTINCT pd.Original_Record_ID) as Total_Publications,
    SUM(mp.[Cited by]) as Total_Citations,
    ROUND(CAST(SUM(mp.[Cited by]) AS FLOAT) / COUNT(DISTINCT pd.Original_Record_ID), 2) as Avg_Citations
FROM publication_departments pd
JOIN master_publications mp ON pd.Original_Record_ID = mp.Original_Record_ID
GROUP BY pd.Department
ORDER BY Total_Publications DESC;
""", conn)
print(f"Total departments found: {len(dept_df)}")
print(dept_df.head(10))

# Check institutes from publication_institutes
inst_df = pd.read_sql("""
SELECT 
    pi.Institute,
    COUNT(DISTINCT pi.Original_Record_ID) as Total_Publications,
    SUM(mp.[Cited by]) as Total_Citations,
    ROUND(CAST(SUM(mp.[Cited by]) AS FLOAT) / COUNT(DISTINCT pi.Original_Record_ID), 2) as Avg_Citations
FROM publication_institutes pi
JOIN master_publications mp ON pi.Original_Record_ID = mp.Original_Record_ID
GROUP BY pi.Institute
ORDER BY Total_Publications DESC;
""", conn)
print(f"\nTotal institutes found: {len(inst_df)}")
print(inst_df.head(15))

# Check faculties in year_faculty_stats or from departments mapping
fac_from_year = pd.read_sql("""
SELECT 
    Faculty,
    SUM(Total_Publications) as sum_pubs,
    SUM(Total_Citations) as sum_cits
FROM year_faculty_stats
GROUP BY Faculty
ORDER BY sum_pubs DESC;
""", conn)
print(f"\nTotal faculties in year_faculty_stats: {len(fac_from_year)}")
print(fac_from_year)

# Check faculty mapping in year_department_stats
dept_fac_map = pd.read_sql("""
SELECT DISTINCT Department, Faculty, Institute
FROM year_department_stats;
""", conn)
print(f"\nTotal department-faculty-institute links: {len(dept_fac_map)}")
print("Distinct faculties:", dept_fac_map['Faculty'].dropna().unique())

conn.close()
