import sqlite3
import pandas as pd

conn = sqlite3.connect('data/processed/bhu_analytics.db')

dept_df = pd.read_sql("""
SELECT 
    pd.Department,
    pd.Institute,
    COUNT(DISTINCT pd.Original_Record_ID) as Total_Publications,
    SUM(mp.[Cited by]) as Total_Citations,
    ROUND(CAST(SUM(mp.[Cited by]) AS FLOAT) / COUNT(DISTINCT pd.Original_Record_ID), 2) as Avg_Citations
FROM publication_departments pd
JOIN master_publications mp ON pd.Original_Record_ID = mp.Original_Record_ID
GROUP BY pd.Department, pd.Institute
ORDER BY Total_Publications DESC;
""", conn)

print("Number of departments:", len(dept_df))
print("\nLowest 15 departments by publications:")
print(dept_df.tail(15))

# Check parent institute/faculty mapping for all departments
dept_map = pd.read_sql("""
SELECT DISTINCT Department, Institute, Faculty
FROM year_department_stats;
""", conn)
print("\nTotal mapped in year_department_stats:", len(dept_map))

conn.close()
