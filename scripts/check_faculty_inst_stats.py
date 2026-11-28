import json
import sqlite3
import pandas as pd

with open('data/processed/year_wise_analytics.json', 'r', encoding='utf-8') as f:
    yw = json.load(f)

print("year_wise_analytics.json keys:", list(yw.keys()))
print("top_faculties:", yw.get('top_faculties'))
print("top_institutes:", yw.get('top_institutes'))
print("top_departments count:", len(yw.get('top_departments', [])))

conn = sqlite3.connect('data/processed/bhu_analytics.db')

# Let's inspect faculty totals from year_faculty_stats
fac_stats = pd.read_sql("""
SELECT 
    Faculty,
    COUNT(DISTINCT Year) as active_years,
    MIN(Year) as min_year,
    MAX(Year) as max_year,
    SUM(Total_Publications) as sum_pubs,
    SUM(Total_Citations) as sum_cits
FROM year_faculty_stats
GROUP BY Faculty
ORDER BY sum_pubs DESC;
""", conn)
print("\nFaculty stats from year_faculty_stats:")
print(fac_stats)

# Let's inspect department counts per faculty
dept_per_fac = pd.read_sql("""
SELECT 
    Faculty,
    COUNT(DISTINCT Department) as dept_count,
    GROUP_CONCAT(DISTINCT Department) as sample_depts
FROM year_department_stats
GROUP BY Faculty
ORDER BY dept_count DESC;
""", conn)
print("\nDepartments per faculty:")
print(dept_per_fac[['Faculty', 'dept_count']])

# Let's inspect department counts per institute
dept_per_inst = pd.read_sql("""
SELECT 
    Institute,
    COUNT(DISTINCT Department) as dept_count
FROM year_department_stats
GROUP BY Institute
ORDER BY dept_count DESC;
""", conn)
print("\nDepartments per institute:")
print(dept_per_inst)

conn.close()
