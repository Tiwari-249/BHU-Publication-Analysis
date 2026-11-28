import sqlite3
import pandas as pd
import numpy as np
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import os

DB_PATH = 'data/processed/bhu_analytics.db'
conn = sqlite3.connect(DB_PATH)

# Baseline totals
TOTAL_INST_PUBS = 48676
TOTAL_INST_CITS = 1093423

# 1. Department Performance Table
dept_query = """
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
"""
df_dept = pd.read_sql(dept_query, conn)
df_dept.insert(0, 'S. No.', range(1, len(df_dept) + 1))
df_dept['Percentage of Institutional Publications'] = (df_dept['Total Publications'] / TOTAL_INST_PUBS * 100).round(2)
df_dept['Percentage of Institutional Citations'] = (df_dept['Total Citations'] / TOTAL_INST_CITS * 100).round(2)

print("Generated df_dept:", df_dept.shape)
print(df_dept.head())

# 2. Faculty Performance Table
# Count distinct departments per faculty
fac_depts = pd.read_sql("""
SELECT Faculty, COUNT(DISTINCT Department) as [Total Departments]
FROM year_department_stats
WHERE Faculty IS NOT NULL
GROUP BY Faculty;
""", conn).set_index('Faculty')

fac_query = """
SELECT 
    m.Faculty as [Faculty Name],
    COUNT(DISTINCT pd.Original_Record_ID) as [Total Publications],
    SUM(mp.[Cited by]) as [Total Citations],
    ROUND(CAST(SUM(mp.[Cited by]) AS FLOAT) / COUNT(DISTINCT pd.Original_Record_ID), 2) as [Average Citations per Publication]
FROM publication_departments pd
JOIN (SELECT DISTINCT Department, Faculty FROM year_department_stats WHERE Faculty IS NOT NULL) m 
    ON pd.Department = m.Department
JOIN master_publications mp ON pd.Original_Record_ID = mp.Original_Record_ID
GROUP BY m.Faculty
ORDER BY [Total Publications] DESC;
"""
df_fac = pd.read_sql(fac_query, conn)
df_fac['Total Departments'] = df_fac['Faculty Name'].map(fac_depts['Total Departments']).fillna(1).astype(int)
df_fac.insert(0, 'S. No.', range(1, len(df_fac) + 1))
# Rearrange columns: S. No., Faculty Name, Total Departments, Total Publications, Total Citations, Average Citations per Publication
cols_fac = ['S. No.', 'Faculty Name', 'Total Departments', 'Total Publications', 'Total Citations', 'Average Citations per Publication']
df_fac = df_fac[cols_fac]
df_fac['Percentage of Institutional Publications'] = (df_fac['Total Publications'] / TOTAL_INST_PUBS * 100).round(2)
df_fac['Percentage of Institutional Citations'] = (df_fac['Total Citations'] / TOTAL_INST_CITS * 100).round(2)

print("\nGenerated df_fac:", df_fac.shape)
print(df_fac)

# 3. Institute Performance Table
inst_depts = pd.read_sql("""
SELECT Institute, COUNT(DISTINCT Department) as [Total Departments]
FROM year_department_stats
WHERE Institute IS NOT NULL
GROUP BY Institute;
""", conn).set_index('Institute')

inst_query = """
SELECT 
    pi.Institute as [Institute Name],
    COUNT(DISTINCT pi.Original_Record_ID) as [Total Publications],
    SUM(mp.[Cited by]) as [Total Citations],
    ROUND(CAST(SUM(mp.[Cited by]) AS FLOAT) / COUNT(DISTINCT pi.Original_Record_ID), 2) as [Average Citations per Publication]
FROM publication_institutes pi
JOIN master_publications mp ON pi.Original_Record_ID = mp.Original_Record_ID
GROUP BY pi.Institute
ORDER BY [Total Publications] DESC;
"""
df_inst = pd.read_sql(inst_query, conn)
df_inst['Total Departments'] = df_inst['Institute Name'].map(inst_depts['Total Departments']).fillna(1).astype(int)
df_inst.insert(0, 'S. No.', range(1, len(df_inst) + 1))
cols_inst = ['S. No.', 'Institute Name', 'Total Departments', 'Total Publications', 'Total Citations', 'Average Citations per Publication']
df_inst = df_inst[cols_inst]
df_inst['Percentage of Institutional Publications'] = (df_inst['Total Publications'] / TOTAL_INST_PUBS * 100).round(2)
df_inst['Percentage of Institutional Citations'] = (df_inst['Total Citations'] / TOTAL_INST_CITS * 100).round(2)

print("\nGenerated df_inst:", df_inst.shape)
print(df_inst)

# 4. Annual Summaries
df_yw_dept = pd.read_sql("""
SELECT 
    Department as [Department Name],
    Year,
    Total_Publications as [Total Publications],
    Total_Citations as [Total Citations]
FROM year_department_stats
ORDER BY [Department Name], Year ASC;
""", conn)

df_yw_fac = pd.read_sql("""
SELECT 
    Faculty as [Faculty Name],
    Year,
    Total_Publications as [Total Publications],
    Total_Citations as [Total Citations]
FROM year_faculty_stats
ORDER BY [Faculty Name], Year ASC;
""", conn)

df_yw_inst = pd.read_sql("""
SELECT 
    Institute as [Institute Name],
    Year,
    Total_Publications as [Total Publications],
    Total_Citations as [Total Citations]
FROM year_institute_stats
ORDER BY [Institute Name], Year ASC;
""", conn)

print(f"\nAnnual summary rows: Dept={len(df_yw_dept)}, Fac={len(df_yw_fac)}, Inst={len(df_yw_inst)}")

conn.close()
