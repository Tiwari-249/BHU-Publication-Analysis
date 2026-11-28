import sqlite3
import pandas as pd

conn = sqlite3.connect('data/processed/bhu_analytics.db')

TOTAL_INST_PUBS = 48676
TOTAL_INST_CITS = 1093423

# Table 1: Department Performance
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

# Table 2: Faculty Performance
fac_depts = pd.read_sql("""
SELECT Faculty, COUNT(DISTINCT Department) as [Total Departments]
FROM year_department_stats
WHERE Faculty IS NOT NULL
GROUP BY Faculty;
""", conn).set_index('Faculty')

fac_query = """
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
"""
df_fac = pd.read_sql(fac_query, conn)
df_fac['Total Departments'] = df_fac['Faculty Name'].map(fac_depts['Total Departments']).fillna(1).astype(int)
df_fac.insert(0, 'S. No.', range(1, len(df_fac) + 1))
df_fac = df_fac[['S. No.', 'Faculty Name', 'Total Departments', 'Total Publications', 'Total Citations', 'Average Citations per Publication']]
df_fac['Percentage of Institutional Publications'] = (df_fac['Total Publications'] / TOTAL_INST_PUBS * 100).round(2)
df_fac['Percentage of Institutional Citations'] = (df_fac['Total Citations'] / TOTAL_INST_CITS * 100).round(2)

# Table 3: Institute Performance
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
df_inst = df_inst[['S. No.', 'Institute Name', 'Total Departments', 'Total Publications', 'Total Citations', 'Average Citations per Publication']]
df_inst['Percentage of Institutional Publications'] = (df_inst['Total Publications'] / TOTAL_INST_PUBS * 100).round(2)
df_inst['Percentage of Institutional Citations'] = (df_inst['Total Citations'] / TOTAL_INST_CITS * 100).round(2)

# Format markdown functions
def to_markdown_table_dept(df):
    lines = [
        "| S. No. | Department Name | Institute/Faculty | Total Publications | Total Citations | Average Citations per Publication | Percentage of Institutional Publications | Percentage of Institutional Citations |",
        "|:---:|---|---|---:|---:|---:|---:|---:|"
    ]
    for _, r in df.iterrows():
        lines.append(f"| {r['S. No.']} | {r['Department Name']} | {r['Institute/Faculty']} | {r['Total Publications']:,} | {r['Total Citations']:,} | {r['Average Citations per Publication']:.2f} | {r['Percentage of Institutional Publications']:.2f}% | {r['Percentage of Institutional Citations']:.2f}% |")
    return "\n".join(lines)

def to_markdown_table_fac(df):
    lines = [
        "| S. No. | Faculty Name | Total Departments | Total Publications | Total Citations | Average Citations per Publication | Percentage of Institutional Publications | Percentage of Institutional Citations |",
        "|:---:|---|---:|---:|---:|---:|---:|---:|"
    ]
    for _, r in df.iterrows():
        lines.append(f"| {r['S. No.']} | {r['Faculty Name']} | {r['Total Departments']} | {r['Total Publications']:,} | {r['Total Citations']:,} | {r['Average Citations per Publication']:.2f} | {r['Percentage of Institutional Publications']:.2f}% | {r['Percentage of Institutional Citations']:.2f}% |")
    return "\n".join(lines)

def to_markdown_table_inst(df):
    lines = [
        "| S. No. | Institute Name | Total Departments | Total Publications | Total Citations | Average Citations per Publication | Percentage of Institutional Publications | Percentage of Institutional Citations |",
        "|:---:|---|---:|---:|---:|---:|---:|---:|"
    ]
    for _, r in df.iterrows():
        lines.append(f"| {r['S. No.']} | {r['Institute Name']} | {r['Total Departments']} | {r['Total Publications']:,} | {r['Total Citations']:,} | {r['Average Citations per Publication']:.2f} | {r['Percentage of Institutional Publications']:.2f}% | {r['Percentage of Institutional Citations']:.2f}% |")
    return "\n".join(lines)

with open('data/processed/markdown_table1_dept.md', 'w', encoding='utf-8') as f:
    f.write(to_markdown_table_dept(df_dept))

with open('data/processed/markdown_table2_fac.md', 'w', encoding='utf-8') as f:
    f.write(to_markdown_table_fac(df_fac))

with open('data/processed/markdown_table3_inst.md', 'w', encoding='utf-8') as f:
    f.write(to_markdown_table_inst(df_inst))

print("Markdown tables written successfully.")
conn.close()
