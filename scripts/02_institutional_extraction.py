import os
import sys
import re
import sqlite3
import pandas as pd
from collections import Counter

print("=" * 70)
print("PHASE 4: INSTITUTIONAL HIERARCHY, AFFILIATION MAPPING & COLLABORATION")
print("=" * 70)

sys.path.append('scripts')
from dept_rules import dept_rules

db_path = os.path.join('data', 'processed', 'bhu_analytics.db')
if not os.path.exists(db_path):
    raise FileNotFoundError(f"Database not found at {db_path}!")

conn = sqlite3.connect(db_path)
print("Reading master_publications from SQLite database...")
df = pd.read_sql_query("""
    SELECT Original_Record_ID, Title, Year, Publication_Year, Authors, Affiliations, 
           [Authors with affiliations], [Source title], [Document Type], Cited_By_Num, Duplicate_Status
    FROM master_publications
""", conn)
print(f"Loaded {len(df):,} records.")

# Compile regex rules
compiled_rules = [(re.compile(p, re.IGNORECASE), dept, inst) for p, dept, inst in dept_rules]

bhu_patterns = [
    r'banaras hindu university', r'benares hindu university', r'benaras hindu university',
    r'bananas hindu university', r'\bbhu\b', r'b\.h\.u\.', r'b\. h\. u\.',
    r'kashi hindu vishwavidyalaya', r'institute of medical sciences', r'institute of science',
    r'institute of agricultural sciences', r'institute of technology.*bhu', r'iit.*bhu',
    r'institute of environment.*sustainable', r'varanasi', r'vanarasi', r'benares', r'benaras'
]
bhu_regex = re.compile('|'.join(bhu_patterns), re.IGNORECASE)

# International detection: affiliations outside India
# If any affiliation explicitly mentions another country or country code
common_countries = [
    'usa', 'united states', 'uk', 'united kingdom', 'germany', 'france', 'japan', 'china',
    'canada', 'australia', 'italy', 'spain', 'south korea', 'korea', 'netherlands', 'brazil',
    'switzerland', 'sweden', 'singapore', 'belgium', 'taiwan', 'russia', 'russian federation',
    'saudi arabia', 'iran', 'malaysia', 'egypt', 'south africa', 'turkey', 'norway', 'austria',
    'poland', 'denmark', 'portugal', 'finland', 'greece', 'mexico', 'ireland', 'new zealand',
    'thailand', 'israel', 'chile', 'czech republic', 'argentina', 'hungary', 'vietnam',
    'pakistan', 'bangladesh', 'nepal', 'sri lanka', 'indonesia', 'philippines', 'nigeria',
    'ethiopia', 'colombia', 'kenya', 'iraq', 'morocco', 'jordan', 'algeria', 'tunisia',
    'qatar', 'uae', 'united arab emirates', 'oman', 'kuwait'
]
int_country_regex = re.compile(r'\b(' + '|'.join(common_countries) + r')\b', re.IGNORECASE)

pub_dept_rows = []
pub_inst_rows = []
pub_updates = []

print("Extracting departments, institutes and collaboration patterns...")

for idx, row in df.iterrows():
    rec_id = row['Original_Record_ID']
    aff_text = str(row['Affiliations']) if pd.notna(row['Affiliations']) else ''
    auth_aff_text = str(row['Authors with affiliations']) if pd.notna(row['Authors with affiliations']) else ''
    combined_aff = aff_text + '; ' + auth_aff_text
    
    parts = [p.strip() for p in combined_aff.split(';') if p.strip()]
    
    depts = set()
    insts = set()
    is_international = 0
    is_national_external = 0
    has_bhu = False
    
    for p in parts:
        is_bhu_part = bool(bhu_regex.search(p))
        if is_bhu_part:
            has_bhu = True
            matched = False
            for pat, dname, iname in compiled_rules:
                if pat.search(p):
                    depts.add(dname)
                    insts.add(iname)
                    matched = True
                    break
            if not matched:
                # BHU recognized but specific department not named -> University Central / General
                depts.add('Banaras Hindu University (Central / General)')
                insts.add('University Central')
        else:
            # Check external
            if int_country_regex.search(p) and not re.search(r'\bindia\b', p, re.IGNORECASE):
                is_international = 1
            elif re.search(r'\bindia\b', p, re.IGNORECASE):
                is_national_external = 1

    # Fallback if no BHU part matched but record is in BHU dataset
    if not depts:
        depts.add('Banaras Hindu University (Central / General)')
        insts.add('University Central')

    dept_list = sorted(list(depts))
    inst_list = sorted(list(insts))
    
    dept_count = len(dept_list)
    inst_count = len(inst_list)
    
    # Fractional weights
    f_weight_dept = 1.0 / dept_count
    f_weight_inst = 1.0 / inst_count
    
    for d in dept_list:
        # Find corresponding institute
        # Lookup in rules
        i_match = 'University Central'
        for pat, dname, iname in compiled_rules:
            if dname == d:
                i_match = iname
                break
        pub_dept_rows.append((rec_id, d, i_match, f_weight_dept))
        
    for i in inst_list:
        pub_inst_rows.append((rec_id, i, f_weight_inst))
        
    # Interdepartmental collaboration check: 2 or more distinct BHU departments (excluding generic catch-all)
    substantive_depts = [d for d in dept_list if d != 'Banaras Hindu University (Central / General)']
    is_interdepartmental = 1 if len(substantive_depts) >= 2 else 0
    
    # Categorize collaboration type
    if is_international:
        collab_type = 'International Collaboration'
    elif is_interdepartmental:
        collab_type = 'Interdepartmental Collaboration'
    elif is_national_external:
        collab_type = 'National External Collaboration'
    elif len(substantive_depts) == 1:
        collab_type = 'Single Department'
    else:
        collab_type = 'Institutional / Central BHU'
        
    pub_updates.append((
        '; '.join(dept_list),
        '; '.join(inst_list),
        dept_count,
        inst_count,
        is_interdepartmental,
        is_international,
        collab_type,
        rec_id
    ))

print(f"Total publication-department relationships: {len(pub_dept_rows):,}")
print(f"Total publication-institute relationships: {len(pub_inst_rows):,}")

# Store in database
cursor = conn.cursor()

print("Creating publication_departments table...")
cursor.execute("DROP TABLE IF EXISTS publication_departments;")
cursor.execute("""
    CREATE TABLE publication_departments (
        Original_Record_ID TEXT,
        Department TEXT,
        Institute TEXT,
        Fractional_Weight REAL
    );
""")
cursor.executemany("INSERT INTO publication_departments VALUES (?, ?, ?, ?);", pub_dept_rows)
cursor.execute("CREATE INDEX idx_pd_rec_id ON publication_departments (Original_Record_ID);")
cursor.execute("CREATE INDEX idx_pd_dept ON publication_departments (Department);")
cursor.execute("CREATE INDEX idx_pd_inst ON publication_departments (Institute);")

print("Creating publication_institutes table...")
cursor.execute("DROP TABLE IF EXISTS publication_institutes;")
cursor.execute("""
    CREATE TABLE publication_institutes (
        Original_Record_ID TEXT,
        Institute TEXT,
        Fractional_Weight REAL
    );
""")
cursor.executemany("INSERT INTO publication_institutes VALUES (?, ?, ?);", pub_inst_rows)
cursor.execute("CREATE INDEX idx_pi_rec_id ON publication_institutes (Original_Record_ID);")
cursor.execute("CREATE INDEX idx_pi_inst ON publication_institutes (Institute);")

print("Updating master_publications with mapped departments and collaboration flags...")
cursor.execute("ALTER TABLE master_publications ADD COLUMN Mapped_Departments TEXT;")
cursor.execute("ALTER TABLE master_publications ADD COLUMN Mapped_Institutes TEXT;")
cursor.execute("ALTER TABLE master_publications ADD COLUMN Department_Count INTEGER;")
cursor.execute("ALTER TABLE master_publications ADD COLUMN Institute_Count INTEGER;")
cursor.execute("ALTER TABLE master_publications ADD COLUMN Is_Interdepartmental INTEGER;")
cursor.execute("ALTER TABLE master_publications ADD COLUMN Is_International INTEGER;")
cursor.execute("ALTER TABLE master_publications ADD COLUMN Collaboration_Type TEXT;")

cursor.executemany("""
    UPDATE master_publications
    SET Mapped_Departments = ?,
        Mapped_Institutes = ?,
        Department_Count = ?,
        Institute_Count = ?,
        Is_Interdepartmental = ?,
        Is_International = ?,
        Collaboration_Type = ?
    WHERE Original_Record_ID = ?;
""", pub_updates)

conn.commit()
print("Creating indexes on new master_publications columns...")
cursor.execute("CREATE INDEX idx_pub_collab_type ON master_publications (Collaboration_Type);")
cursor.execute("CREATE INDEX idx_pub_is_interdept ON master_publications (Is_Interdepartmental);")
cursor.execute("CREATE INDEX idx_pub_is_intl ON master_publications (Is_International);")
conn.commit()

# Department mapping table export
print("\nExporting standardized department mapping table...")
dept_df = pd.DataFrame(pub_dept_rows, columns=['Original_Record_ID', 'Department', 'Institute', 'Fractional_Weight'])
dept_summary = dept_df.groupby(['Department', 'Institute']).agg(
    Publication_Participations=('Original_Record_ID', 'count'),
    Fractional_Publications=('Fractional_Weight', 'sum')
).reset_index().sort_values(by='Publication_Participations', ascending=False)

dept_summary_csv = os.path.join('data', 'processed', 'department_mapping.csv')
dept_summary.to_csv(dept_summary_csv, index=False)
print(f"Saved {dept_summary_csv} with {len(dept_summary)} standardized departments/units.")

conn.close()
print("\nPhase 4: Institutional Hierarchy & Affiliation Mapping Completed Successfully!")
