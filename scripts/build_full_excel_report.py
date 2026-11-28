import os
import sqlite3
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

DB_PATH = 'data/processed/bhu_analytics.db'
conn = sqlite3.connect(DB_PATH)

TOTAL_INST_PUBS = 48676
TOTAL_INST_CITS = 1093423

# Output paths
os.makedirs('data/processed', exist_ok=True)
os.makedirs('app/static/exports', exist_ok=True)
EXCEL_PATH_1 = 'data/processed/BHU_Organizational_Research_Performance_Report_1903_2027.xlsx'
EXCEL_PATH_2 = 'app/static/exports/BHU_Organizational_Research_Performance_Report_1903_2027.xlsx'

print("Extracting data from SQLite database...")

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

# 2. Faculty Performance Table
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
df_inst = df_inst[['S. No.', 'Institute Name', 'Total Departments', 'Total Publications', 'Total Citations', 'Average Citations per Publication']]
df_inst['Percentage of Institutional Publications'] = (df_inst['Total Publications'] / TOTAL_INST_PUBS * 100).round(2)
df_inst['Percentage of Institutional Citations'] = (df_inst['Total Citations'] / TOTAL_INST_CITS * 100).round(2)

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

conn.close()

print(f"Dataframes ready: Depts={len(df_dept)}, Facs={len(df_fac)}, Insts={len(df_inst)}")
print(f"Annual rows: DeptYW={len(df_yw_dept)}, FacYW={len(df_yw_fac)}, InstYW={len(df_yw_inst)}")

# Styling definitions for openpyxl
HEADER_FILL = PatternFill(start_color="800000", end_color="800000", fill_type="solid") # BHU Maroon
SUBHEADER_FILL = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid") # Navy
ZEBRA_FILL = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid") # Very light gray/blue
TOTAL_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid") # Light Amber

HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
TITLE_FONT = Font(name="Calibri", size=16, bold=True, color="800000")
SUBTITLE_FONT = Font(name="Calibri", size=11, italic=True, color="475569")
BOLD_FONT = Font(name="Calibri", size=11, bold=True, color="000000")
REGULAR_FONT = Font(name="Calibri", size=11, color="000000")

THIN_BORDER = Border(
    left=Side(style='thin', color='E2E8F0'),
    right=Side(style='thin', color='E2E8F0'),
    top=Side(style='thin', color='E2E8F0'),
    bottom=Side(style='thin', color='E2E8F0')
)
TOP_DOUBLE_BORDER = Border(
    top=Side(style='thin', color='000000'),
    bottom=Side(style='double', color='000000')
)

wb = openpyxl.Workbook()
# Remove default sheet
wb.remove(wb.active)

def style_table_sheet(ws, title, subtitle, df, num_cols_map):
    # Add title and subtitle
    ws['A1'] = title
    ws['A1'].font = TITLE_FONT
    ws['A2'] = subtitle
    ws['A2'].font = SUBTITLE_FONT
    
    start_row = 4
    headers = list(df.columns)
    
    # Write header
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=start_row, column=col_idx, value=h)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center" if "No." in h or "Year" in h else ("right" if "Total" in h or "Avg" in h or "Percentage" in h or "Departments" in h else "left"), vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[start_row].height = 28
    
    # Write data rows
    for row_idx, row_data in enumerate(df.values, start_row + 1):
        is_even = (row_idx % 2 == 0)
        for col_idx, val in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.font = REGULAR_FONT
            cell.border = THIN_BORDER
            if is_even:
                cell.fill = ZEBRA_FILL
                
            col_name = headers[col_idx - 1]
            if col_name in num_cols_map:
                cell.number_format = num_cols_map[col_name]
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif "No." in col_name or "Year" in col_name:
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[row_idx].height = 20

    # Auto-adjust column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row >= start_row and cell.value is not None:
                max_len = max(max_len, len(str(cell.value)))
        header_len = len(str(ws.cell(row=start_row, column=col[0].column).value or ''))
        ws.column_dimensions[col_letter].width = max(max_len + 3, header_len + 4, 12)

# Sheet 1: Department Performance Table
ws_dept = wb.create_sheet(title="Department_Performance")
style_table_sheet(
    ws_dept,
    "Banaras Hindu University - Department-Wise Research Performance Report (1903–2027)",
    "Comprehensive scientometric analysis across all 111 verified departments and academic units | Unified Scopus Master Baseline (48,676 records, 1,093,423 citations)",
    df_dept,
    {
        'Total Publications': '#,##0',
        'Total Citations': '#,##0',
        'Average Citations per Publication': '#,##0.00',
        'Percentage of Institutional Publications': '0.00"%"',
        'Percentage of Institutional Citations': '0.00"%"'
    }
)

# Sheet 2: Faculty Performance Table
ws_fac = wb.create_sheet(title="Faculty_Performance")
style_table_sheet(
    ws_fac,
    "Banaras Hindu University - Faculty-Wise Research Performance Report (1903–2027)",
    "Comprehensive scientometric analysis across all 14 university faculties | Unified Scopus Master Baseline (48,676 records, 1,093,423 citations)",
    df_fac,
    {
        'Total Departments': '#,##0',
        'Total Publications': '#,##0',
        'Total Citations': '#,##0',
        'Average Citations per Publication': '#,##0.00',
        'Percentage of Institutional Publications': '0.00"%"',
        'Percentage of Institutional Citations': '0.00"%"'
    }
)

# Sheet 3: Institute Performance Table
ws_inst = wb.create_sheet(title="Institute_Performance")
style_table_sheet(
    ws_inst,
    "Banaras Hindu University - Institute-Wise Research Performance Report (1903–2027)",
    "Comprehensive scientometric analysis across all 18 university institutes and major faculties | Unified Scopus Master Baseline (48,676 records, 1,093,423 citations)",
    df_inst,
    {
        'Total Departments': '#,##0',
        'Total Publications': '#,##0',
        'Total Citations': '#,##0',
        'Average Citations per Publication': '#,##0.00',
        'Percentage of Institutional Publications': '0.00"%"',
        'Percentage of Institutional Citations': '0.00"%"'
    }
)

# Sheet 4: Annual Summaries - Department
ws_yw_dept = wb.create_sheet(title="Department_Annual_Summary")
style_table_sheet(
    ws_yw_dept,
    "Banaras Hindu University - Department-Wise Annual Output & Citation Summary (1903–2027)",
    "Yearly publication counts and total citation accruals across all 111 departments (3,303 unit-year records)",
    df_yw_dept,
    {
        'Total Publications': '#,##0',
        'Total Citations': '#,##0'
    }
)

# Sheet 5: Annual Summaries - Faculty
ws_yw_fac = wb.create_sheet(title="Faculty_Annual_Summary")
style_table_sheet(
    ws_yw_fac,
    "Banaras Hindu University - Faculty-Wise Annual Output & Citation Summary (1903–2027)",
    "Yearly publication counts and total citation accruals across all 14 faculties (605 unit-year records)",
    df_yw_fac,
    {
        'Total Publications': '#,##0',
        'Total Citations': '#,##0'
    }
)

# Sheet 6: Annual Summaries - Institute
ws_yw_inst = wb.create_sheet(title="Institute_Annual_Summary")
style_table_sheet(
    ws_yw_inst,
    "Banaras Hindu University - Institute-Wise Annual Output & Citation Summary (1903–2027)",
    "Yearly publication counts and total citation accruals across all 18 institutes (656 unit-year records)",
    df_yw_inst,
    {
        'Total Publications': '#,##0',
        'Total Citations': '#,##0'
    }
)

# Sheet 7: Summary Overview & Metadata
ws_ov = wb.create_sheet(title="Summary_and_Metadata", index=0)
ws_ov['A1'] = "BHU INSTITUTIONAL RESEARCH PERFORMANCE REPORT (1903–2027)"
ws_ov['A1'].font = Font(name="Calibri", size=18, bold=True, color="800000")
ws_ov['A2'] = "Department-Wise, Faculty-Wise, and Institute-Wise Scientometric Performance"
ws_ov['A2'].font = Font(name="Calibri", size=12, italic=True, color="475569")

metadata_rows = [
    ("Institutional Baseline Metric", "Institutional Value", "Analytical Notes"),
    ("Total Verified Scopus Publication Records", 48676, "100% preservation rate against 48,677 expected master baseline records"),
    ("Total Citations Accrued", 1093423, "Sum of all Scopus cited-by counts across master collection (as of November 2026 retrieval)"),
    ("Overall Institutional Average Citations / Paper", 22.46, "Total Citations divided by Total Publications"),
    ("Institutional h-index", 291, "291 university publications have received at least 291 global citations"),
    ("Total Verified Researchers / Faculty Profiles", 87971, "Cleaned, standardized full names linked to Scopus Author IDs"),
    ("Total Active Academic Departments / Units", 111, "Standardized departmental entities across university institutes and faculties"),
    ("Total Academic Faculties", 14, "Primary university faculties in accordance with BHU Statutes"),
    ("Total University Institutes & Major Faculties", 18, "Institutes, faculties, and collegiate entities mapped in publication records"),
    ("Earliest Recorded Publication Year", 1903, "Earliest historical scholarly publication record in Scopus"),
    ("Latest Recorded Publication Year", 2027, "Advance publication entries indexed in Scopus database"),
    ("Total Publication Participations (Dept Level)", 61022, "Multi-department co-authorships attributed to each participating unit"),
    ("Total Department-Year Annual Records", 3303, "Complete non-zero longitudinal annual productivity records"),
    ("Total Faculty-Year Annual Records", 605, "Longitudinal annual performance records for all 14 faculties"),
    ("Total Institute-Year Annual Records", 656, "Longitudinal annual performance records for all 18 institutes")
]

ws_ov.row_dimensions[4].height = 26
for c_idx, h in enumerate(metadata_rows[0], 1):
    cell = ws_ov.cell(row=4, column=c_idx, value=h)
    cell.font = HEADER_FONT
    cell.fill = SUBHEADER_FILL
    cell.alignment = Alignment(horizontal="center" if c_idx == 2 else "left", vertical="center")
    cell.border = THIN_BORDER

for r_idx, r_data in enumerate(metadata_rows[1:], 5):
    for c_idx, val in enumerate(r_data, 1):
        cell = ws_ov.cell(row=r_idx, column=c_idx, value=val)
        cell.font = BOLD_FONT if c_idx == 1 else REGULAR_FONT
        cell.border = THIN_BORDER
        if r_idx % 2 == 0:
            cell.fill = ZEBRA_FILL
        if c_idx == 2:
            if isinstance(val, int):
                cell.number_format = '#,##0'
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif isinstance(val, float):
                cell.number_format = '#,##0.00'
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="center", vertical="center")
        else:
            cell.alignment = Alignment(horizontal="left", vertical="center")
    ws_ov.row_dimensions[r_idx].height = 22

ws_ov.column_dimensions['A'].width = 46
ws_ov.column_dimensions['B'].width = 24
ws_ov.column_dimensions['C'].width = 75

# Save workbook to both paths
wb.save(EXCEL_PATH_1)
wb.save(EXCEL_PATH_2)

print(f"Workbook successfully saved to:")
print(f"  1. {EXCEL_PATH_1} ({os.path.getsize(EXCEL_PATH_1):,} bytes)")
print(f"  2. {EXCEL_PATH_2} ({os.path.getsize(EXCEL_PATH_2):,} bytes)")
