import sqlite3
import pandas as pd

conn = sqlite3.connect('data/processed/bhu_analytics.db')

# 1. Departments
# Each publication has a row in publication_departments
dept_stats = pd.read_sql("""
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
print("Departments count:", len(dept_stats))
print("Sum of department publications (participations):", dept_stats['Total_Publications'].sum())
print("Sum of department citations:", dept_stats['Total_Citations'].sum())

# 2. Institutes
# In publication_institutes:
inst_stats = pd.read_sql("""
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
print("\nInstitutes count:", len(inst_stats))
print(inst_stats)

# 3. Faculties
# How is Faculty mapped to publications?
# Let's check year_department_stats or publication_departments mapped to faculty
dept_to_fac = pd.read_sql("""
SELECT DISTINCT Department, Faculty 
FROM year_department_stats
WHERE Faculty IS NOT NULL;
""", conn)
print("\nDept to Faculty map size:", len(dept_to_fac))

# Join publication_departments with dept_to_fac to get deduplicated publication count per faculty:
fac_stats = pd.read_sql("""
SELECT 
    m.Faculty,
    COUNT(DISTINCT pd.Original_Record_ID) as Total_Publications,
    SUM(mp.[Cited by]) as Total_Citations,
    ROUND(CAST(SUM(mp.[Cited by]) AS FLOAT) / COUNT(DISTINCT pd.Original_Record_ID), 2) as Avg_Citations
FROM publication_departments pd
JOIN (SELECT DISTINCT Department, Faculty FROM year_department_stats WHERE Faculty IS NOT NULL) m 
    ON pd.Department = m.Department
JOIN master_publications mp ON pd.Original_Record_ID = mp.Original_Record_ID
GROUP BY m.Faculty
ORDER BY Total_Publications DESC;
""", conn)
print("\nFaculties count (deduplicated at faculty level):", len(fac_stats))
print(fac_stats)

conn.close()
