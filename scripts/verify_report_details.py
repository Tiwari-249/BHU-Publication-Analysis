import sqlite3
import pandas as pd

conn = sqlite3.connect('data/processed/bhu_analytics.db')
TOTAL_INST_PUBS = 48676
TOTAL_INST_CITS = 1093423

# 1. Departments Table
dept_df = pd.read_sql("""
SELECT 
    pd.Department as [Department Name],
    COALESCE(yd.Institute, pd.Institute) as [Institute/Faculty],
    COUNT(DISTINCT pd.Original_Record_ID) as [Total Publications],
    SUM(mp.[Cited by]) as [Total Citations],
    ROUND(CAST(SUM(mp.[Cited by]) AS FLOAT) / COUNT(DISTINCT pd.Original_Record_ID), 2) as [Average Citations per Publication]
FROM publication_departments pd
JOIN master_publications mp ON pd.Original_Record_ID = mp.Original_Record_ID
LEFT JOIN (SELECT DISTINCT Department, Institute FROM year_department_stats) yd ON pd.Department = yd.Department
GROUP BY pd.Department
ORDER BY [Total Publications] DESC;
""", conn)
dept_df.insert(0, 'S. No.', range(1, len(dept_df) + 1))
dept_df['Percentage of Institutional Publications'] = (dept_df['Total Publications'] / TOTAL_INST_PUBS * 100).round(2)
dept_df['Percentage of Institutional Citations'] = (dept_df['Total Citations'] / TOTAL_INST_CITS * 100).round(2)

# 2. Faculties Table
fac_depts = pd.read_sql("""
SELECT Faculty, COUNT(DISTINCT Department) as [Total Departments]
FROM year_department_stats
WHERE Faculty IS NOT NULL
GROUP BY Faculty;
""", conn).set_index('Faculty')

fac_df = pd.read_sql("""
SELECT 
    p.Faculty as [Faculty Name],
    COUNT(DISTINCT p.Original_Record_ID) as [Total Publications],
    SUM(p.Cited_by) as [Total Citations],
    ROUND(CAST(SUM(p.Cited_by) AS FLOAT) / COUNT(DISTINCT p.Original_Record_ID), 2) as [Average Citations per Publication]
FROM (
    SELECT DISTINCT m.Faculty, pd.Original_Record_ID, mp.[Cited by] as Cited_by
    FROM publication_departments pd
    JOIN (SELECT DISTINCT Department, Faculty FROM year_department_stats WHERE Faculty IS NOT NULL) m 
        ON pd.Department = m.Department
    JOIN master_publications mp ON pd.Original_Record_ID = mp.Original_Record_ID
) p
GROUP BY p.Faculty
ORDER BY [Total Publications] DESC;
""", conn)
fac_df['Total Departments'] = fac_df['Faculty Name'].map(fac_depts['Total Departments']).fillna(1).astype(int)
fac_df.insert(0, 'S. No.', range(1, len(fac_df) + 1))
fac_df = fac_df[['S. No.', 'Faculty Name', 'Total Departments', 'Total Publications', 'Total Citations', 'Average Citations per Publication']]
fac_df['Percentage of Institutional Publications'] = (fac_df['Total Publications'] / TOTAL_INST_PUBS * 100).round(2)
fac_df['Percentage of Institutional Citations'] = (fac_df['Total Citations'] / TOTAL_INST_CITS * 100).round(2)

# 3. Institutes Table
inst_depts = pd.read_sql("""
SELECT Institute, COUNT(DISTINCT Department) as [Total Departments]
FROM year_department_stats
WHERE Institute IS NOT NULL
GROUP BY Institute;
""", conn).set_index('Institute')

inst_df = pd.read_sql("""
SELECT 
    pi.Institute as [Institute Name],
    COUNT(DISTINCT pi.Original_Record_ID) as [Total Publications],
    SUM(mp.[Cited by]) as [Total Citations],
    ROUND(CAST(SUM(mp.[Cited by]) AS FLOAT) / COUNT(DISTINCT pi.Original_Record_ID), 2) as [Average Citations per Publication]
FROM publication_institutes pi
JOIN master_publications mp ON pi.Original_Record_ID = mp.Original_Record_ID
GROUP BY pi.Institute
ORDER BY [Total Publications] DESC;
""", conn)
inst_df['Total Departments'] = inst_df['Institute Name'].map(inst_depts['Total Departments']).fillna(1).astype(int)
inst_df.insert(0, 'S. No.', range(1, len(inst_df) + 1))
inst_df = inst_df[['S. No.', 'Institute Name', 'Total Departments', 'Total Publications', 'Total Citations', 'Average Citations per Publication']]
inst_df['Percentage of Institutional Publications'] = (inst_df['Total Publications'] / TOTAL_INST_PUBS * 100).round(2)
inst_df['Percentage of Institutional Citations'] = (inst_df['Total Citations'] / TOTAL_INST_CITS * 100).round(2)

print("=== FACULTIES TABLE ===")
print(fac_df.to_string())

print("\n=== INSTITUTES TABLE ===")
print(inst_df.to_string())

print("\n=== TOP 10 DEPTS BY PUBS ===")
print(dept_df.head(10)[['S. No.', 'Department Name', 'Total Publications', 'Total Citations', 'Average Citations per Publication', 'Percentage of Institutional Publications', 'Percentage of Institutional Citations']].to_string())

print("\n=== TOP 10 DEPTS BY CITATIONS ===")
print(dept_df.sort_values(by='Total Citations', ascending=False).head(10)[['S. No.', 'Department Name', 'Total Publications', 'Total Citations', 'Average Citations per Publication', 'Percentage of Institutional Citations']].to_string())

print("\n=== HIGHEST AVG CITATIONS DEPTS (Min 50 pubs) ===")
print(dept_df[dept_df['Total Publications'] >= 50].sort_values(by='Average Citations per Publication', ascending=False).head(10)[['S. No.', 'Department Name', 'Total Publications', 'Total Citations', 'Average Citations per Publication']].to_string())

print("\n=== HIGH PUBS (>500) BUT RELATIVELY LOW AVG CITATIONS (<15) ===")
print(dept_df[(dept_df['Total Publications'] >= 500) & (dept_df['Average Citations per Publication'] < 15)].sort_values(by='Average Citations per Publication')[['Department Name', 'Total Publications', 'Total Citations', 'Average Citations per Publication']].to_string())

print("\n=== LOWER PUBS (<500, min 20) BUT COMPARATIVELY HIGH AVG CITATIONS (>=35) ===")
print(dept_df[(dept_df['Total Publications'] < 500) & (dept_df['Total Publications'] >= 20) & (dept_df['Average Citations per Publication'] >= 35)].sort_values(by='Average Citations per Publication', ascending=False)[['Department Name', 'Total Publications', 'Total Citations', 'Average Citations per Publication']].to_string())

conn.close()
