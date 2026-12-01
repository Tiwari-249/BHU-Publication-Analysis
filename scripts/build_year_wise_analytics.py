import os
import sqlite3
import json
from collections import defaultdict

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'processed', 'bhu_analytics.db'))
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

print("Calculating institutional yearly totals...")
# Institutional yearly totals (baseline)
inst_years_raw = c.execute("""
    SELECT Publication_Year, COUNT(*) as Total_Pubs, SUM(Cited_By_Num) as Total_Cits
    FROM master_publications
    WHERE Publication_Year IS NOT NULL AND Publication_Year != ''
    GROUP BY Publication_Year
    ORDER BY Publication_Year ASC;
""").fetchall()

inst_year_map = {r[0]: {'pubs': r[1], 'cits': r[2] or 0} for r in inst_years_raw}

# Define Faculty mapping for each Institute/Department
def get_faculty(dept, inst):
    if 'Medical' in inst or 'Medicine' in dept or 'Surgery' in dept or 'Pediatrics' in dept or 'Pathology' in dept:
        if 'Ayurved' in dept or 'Ayurveda' in inst:
            return 'Faculty of Ayurveda'
        if 'Dental' in dept or 'Dental' in inst:
            return 'Faculty of Dental Sciences'
        return 'Faculty of Medicine'
    if 'Agricultural' in inst or 'Agronomy' in dept or 'Plant Pathology' in dept or 'Genetics and Plant' in dept:
        return 'Faculty of Agriculture'
    if 'Engineering' in inst or 'IIT' in inst or 'Metallurg' in dept or 'Mining' in dept or 'Ceramic' in dept:
        return 'Faculty of Engineering & Technology'
    if 'Environment' in inst or 'Environment' in dept:
        return 'Faculty of Environment & Sustainable Development'
    if 'Management' in inst or 'Management' in dept:
        return 'Faculty of Management Studies'
    if 'Commerce' in inst or 'Commerce' in dept:
        return 'Faculty of Commerce'
    if 'Law' in inst or 'Law' in dept:
        return 'Faculty of Law'
    if 'Education' in inst or 'Education' in dept:
        return 'Faculty of Education'
    if 'Social Sciences' in inst or 'History' in dept or 'Economics' in dept or 'Political' in dept or 'Psychology' in dept or 'Sociology' in dept:
        return 'Faculty of Social Sciences'
    if 'Arts' in inst or 'English' in dept or 'Hindi' in dept or 'Sanskrit' in dept or 'Philosophy' in dept:
        if 'Sanskrit Vidya' in inst or 'Dharma' in dept:
            return 'Faculty of Sanskrit Vidya Dharma Vijnan'
        if 'Visual' in inst or 'Visual' in dept:
            return 'Faculty of Visual Arts'
        return 'Faculty of Arts'
    if 'Science' in inst:
        return 'Faculty of Science'
    if 'Mahila' in inst or 'Mahila' in dept:
        return 'Mahila Mahavidyalaya'
    return 'University Central'

# 1. Department Year Stats
print("Computing Department Annual Performance...")
c.execute("DROP TABLE IF EXISTS year_department_stats;")
c.execute("""
    CREATE TABLE year_department_stats (
        Year INTEGER,
        Department TEXT,
        Institute TEXT,
        Faculty TEXT,
        Total_Publications INTEGER,
        Total_Citations INTEGER,
        Avg_Citations REAL,
        Publication_Contribution_Pct REAL,
        Citation_Contribution_Pct REAL,
        PRIMARY KEY (Year, Department)
    );
""")

dept_years = c.execute("""
    SELECT 
        mp.Publication_Year,
        pd.Department,
        pd.Institute,
        COUNT(DISTINCT mp.Original_Record_ID) as Total_Publications,
        SUM(mp.Cited_By_Num) as Total_Citations
    FROM publication_departments pd
    JOIN master_publications mp ON pd.Original_Record_ID = mp.Original_Record_ID
    WHERE mp.Publication_Year IS NOT NULL AND mp.Publication_Year != '' AND pd.Department IS NOT NULL AND pd.Department != ''
    GROUP BY mp.Publication_Year, pd.Department, pd.Institute;
""").fetchall()

dept_rows = []
for r in dept_years:
    year = r[0]
    dept = r[1]
    inst = r[2] or 'University Central'
    faculty = get_faculty(dept, inst)
    pubs = r[3]
    cits = r[4] or 0
    avg_cits = round(cits / pubs, 2) if pubs else 0.0
    inst_p = inst_year_map.get(year, {}).get('pubs', 1)
    inst_c = inst_year_map.get(year, {}).get('cits', 0)
    pub_pct = round((pubs / inst_p) * 100, 2) if inst_p else 0.0
    cit_pct = round((cits / inst_c) * 100, 2) if inst_c > 0 else 0.0
    dept_rows.append((year, dept, inst, faculty, pubs, cits, avg_cits, pub_pct, cit_pct))

c.executemany("""
    INSERT INTO year_department_stats VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
""", dept_rows)
print(f"Inserted {len(dept_rows)} rows into year_department_stats.")

# 2. Institute Year Stats
print("Computing Institute Annual Performance...")
c.execute("DROP TABLE IF EXISTS year_institute_stats;")
c.execute("""
    CREATE TABLE year_institute_stats (
        Year INTEGER,
        Institute TEXT,
        Total_Publications INTEGER,
        Total_Citations INTEGER,
        Avg_Citations REAL,
        Publication_Contribution_Pct REAL,
        Citation_Contribution_Pct REAL,
        PRIMARY KEY (Year, Institute)
    );
""")

inst_years = c.execute("""
    SELECT 
        mp.Publication_Year,
        pi.Institute,
        COUNT(DISTINCT mp.Original_Record_ID) as Total_Publications,
        SUM(mp.Cited_By_Num) as Total_Citations
    FROM publication_institutes pi
    JOIN master_publications mp ON pi.Original_Record_ID = mp.Original_Record_ID
    WHERE mp.Publication_Year IS NOT NULL AND mp.Publication_Year != '' AND pi.Institute IS NOT NULL AND pi.Institute != ''
    GROUP BY mp.Publication_Year, pi.Institute;
""").fetchall()

inst_rows = []
for r in inst_years:
    year = r[0]
    inst = r[1]
    pubs = r[2]
    cits = r[3] or 0
    avg_cits = round(cits / pubs, 2) if pubs else 0.0
    inst_p = inst_year_map.get(year, {}).get('pubs', 1)
    inst_c = inst_year_map.get(year, {}).get('cits', 0)
    pub_pct = round((pubs / inst_p) * 100, 2) if inst_p else 0.0
    cit_pct = round((cits / inst_c) * 100, 2) if inst_c > 0 else 0.0
    inst_rows.append((year, inst, pubs, cits, avg_cits, pub_pct, cit_pct))

c.executemany("""
    INSERT INTO year_institute_stats VALUES (?, ?, ?, ?, ?, ?, ?);
""", inst_rows)
print(f"Inserted {len(inst_rows)} rows into year_institute_stats.")

# 3. Faculty Year Stats
print("Computing Faculty Annual Performance...")
c.execute("DROP TABLE IF EXISTS year_faculty_stats;")
c.execute("""
    CREATE TABLE year_faculty_stats (
        Year INTEGER,
        Faculty TEXT,
        Total_Publications INTEGER,
        Total_Citations INTEGER,
        Avg_Citations REAL,
        Publication_Contribution_Pct REAL,
        Citation_Contribution_Pct REAL,
        PRIMARY KEY (Year, Faculty)
    );
""")

faculty_dict = defaultdict(lambda: {'pubs': 0, 'cits': 0})
# Aggregate at faculty level per publication to avoid double counting within faculty
fac_pubs = c.execute("""
    SELECT DISTINCT mp.Original_Record_ID, mp.Publication_Year, pd.Department, pd.Institute, mp.Cited_By_Num
    FROM publication_departments pd
    JOIN master_publications mp ON pd.Original_Record_ID = mp.Original_Record_ID
    WHERE mp.Publication_Year IS NOT NULL AND mp.Publication_Year != '';
""").fetchall()

seen_fac_pubs = set()
for r in fac_pubs:
    pid = r[0]
    year = r[1]
    dept = r[2]
    inst = r[3] or 'University Central'
    cits = r[4] or 0
    fac = get_faculty(dept, inst)
    key = (year, fac, pid)
    if key not in seen_fac_pubs:
        seen_fac_pubs.add(key)
        faculty_dict[(year, fac)]['pubs'] += 1
        faculty_dict[(year, fac)]['cits'] += cits

faculty_rows = []
for (year, fac), data in faculty_dict.items():
    pubs = data['pubs']
    cits = data['cits']
    avg_cits = round(cits / pubs, 2) if pubs else 0.0
    inst_p = inst_year_map.get(year, {}).get('pubs', 1)
    inst_c = inst_year_map.get(year, {}).get('cits', 0)
    pub_pct = round((pubs / inst_p) * 100, 2) if inst_p else 0.0
    cit_pct = round((cits / inst_c) * 100, 2) if inst_c > 0 else 0.0
    faculty_rows.append((year, fac, pubs, cits, avg_cits, pub_pct, cit_pct))

c.executemany("""
    INSERT INTO year_faculty_stats VALUES (?, ?, ?, ?, ?, ?, ?);
""", faculty_rows)
print(f"Inserted {len(faculty_rows)} rows into year_faculty_stats.")

conn.commit()

# Create indexes for speed
c.execute("CREATE INDEX IF NOT EXISTS idx_yds_year ON year_department_stats(Year);")
c.execute("CREATE INDEX IF NOT EXISTS idx_yds_dept ON year_department_stats(Department);")
c.execute("CREATE INDEX IF NOT EXISTS idx_yis_year ON year_institute_stats(Year);")
c.execute("CREATE INDEX IF NOT EXISTS idx_yis_inst ON year_institute_stats(Institute);")
c.execute("CREATE INDEX IF NOT EXISTS idx_yfs_year ON year_faculty_stats(Year);")
c.execute("CREATE INDEX IF NOT EXISTS idx_yfs_fac ON year_faculty_stats(Faculty);")

conn.commit()
conn.close()
print("All year-wise performance tables created and indexed.")
