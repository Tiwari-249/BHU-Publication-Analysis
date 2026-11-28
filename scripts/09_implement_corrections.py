import os
import sys
import re
import json
import sqlite3
import pandas as pd
import numpy as np
from collections import Counter, defaultdict

print("=" * 70)
print("PHASE 9: COMPREHENSIVE CORRECTIONS, OPTIMISATION & ENHANCEMENT")
print("1. Researchers' Full Names Standardisation")
print("2. Subject Area Extraction & Analytics")
print("3. Research Domain Classification & Emerging Themes")
print("4. Network Collaboration Verification")
print("=" * 70)

db_path = os.path.join('data', 'processed', 'bhu_analytics.db')
if not os.path.exists(db_path):
    raise FileNotFoundError(f"Database not found at {db_path}!")

conn = sqlite3.connect(db_path)
cur = conn.cursor()

# =========================================================================
# PART 1: RESEARCHERS FULL NAMES FORMATTING & UPDATES
# =========================================================================
print("\n--- 1. Formatting Researchers' Full Names ---")

def format_single_name(raw_name):
    if not raw_name or pd.isna(raw_name):
        return ""
    name_str = str(raw_name).strip()
    # Remove Scopus ID in parentheses if present e.g. "Sundar, Shyam (7103328080)" -> "Sundar, Shyam"
    name_str = re.sub(r'\s*\(\d+\)\s*', '', name_str).strip()
    if not name_str:
        return ""
    if ',' in name_str:
        parts = [p.strip() for p in name_str.split(',', 1)]
        if len(parts) == 2 and parts[1]:
            # Convert "Lastname, Firstname" to "Firstname Lastname"
            return f"{parts[1]} {parts[0]}"
        return parts[0]
    return name_str

def format_publication_author_full_names(raw_full_names_str, fallback_short_str=""):
    if raw_full_names_str and str(raw_full_names_str).strip() not in ['', 'nan']:
        raw_list = str(raw_full_names_str).split(';')
        cleaned = [format_single_name(n) for n in raw_list if n.strip()]
        if cleaned:
            return "; ".join(cleaned)
    if fallback_short_str and str(fallback_short_str).strip() not in ['', 'nan']:
        return str(fallback_short_str).strip()
    return "Unknown Researcher"

# Update researchers table with Formatted_Full_Name
print("Updating researchers table with Formatted_Full_Name...")
cur.execute("PRAGMA table_info(researchers);")
r_cols = [c[1] for c in cur.fetchall()]
if 'Formatted_Full_Name' not in r_cols:
    cur.execute("ALTER TABLE researchers ADD COLUMN Formatted_Full_Name TEXT;")

cur.execute("SELECT Author_ID, Author_Name, Author_Full_Name FROM researchers;")
researchers_rows = cur.fetchall()

update_res_data = []
for aid, short_name, full_name in researchers_rows:
    display_full = format_single_name(full_name) if full_name else format_single_name(short_name)
    if not display_full:
        display_full = short_name or "Unknown Researcher"
    update_res_data.append((display_full, aid))

cur.executemany("UPDATE researchers SET Formatted_Full_Name = ? WHERE Author_ID = ?;", update_res_data)
conn.commit()
print(f"Updated {len(update_res_data):,} researcher profiles with properly formatted full names.")

# Update master_publications table with Clean_Author_Full_Names
print("Updating master_publications table with Clean_Author_Full_Names...")
cur.execute("PRAGMA table_info(master_publications);")
mp_cols = [c[1] for c in cur.fetchall()]
if 'Clean_Author_Full_Names' not in mp_cols:
    cur.execute("ALTER TABLE master_publications ADD COLUMN Clean_Author_Full_Names TEXT;")

cur.execute("SELECT Original_Record_ID, Authors, [Author full names] FROM master_publications;")
mp_rows = cur.fetchall()

update_mp_data = []
for pid, short_authors, full_authors in mp_rows:
    cleaned_full = format_publication_author_full_names(full_authors, short_authors)
    update_mp_data.append((cleaned_full, pid))

cur.executemany("UPDATE master_publications SET Clean_Author_Full_Names = ? WHERE Original_Record_ID = ?;", update_mp_data)
conn.commit()
print(f"Updated {len(update_mp_data):,} master publication records with clean authors full names.")

# =========================================================================
# PART 2: SUBJECT AREA & RESEARCH DOMAIN EXTRACTION & POPULATION
# =========================================================================
print("\n--- 2. Extracting Subject Areas & Research Domains ---")

DEPT_TO_SUBJECTS = {
    'Department of Physics': ['Physics and Astronomy', 'Materials Science'],
    'Department of Chemistry': ['Chemistry', 'Chemical Engineering'],
    'Department of Mathematics': ['Mathematics'],
    'Department of Statistics': ['Mathematics', 'Decision Sciences'],
    'Department of Computer Science': ['Computer Science'],
    'Department of Botany': ['Agricultural and Biological Sciences', 'Biochemistry, Genetics and Molecular Biology'],
    'Department of Zoology': ['Agricultural and Biological Sciences', 'Biochemistry, Genetics and Molecular Biology'],
    'Department of Geology': ['Earth and Planetary Sciences', 'Environmental Science'],
    'Department of Geophysics': ['Earth and Planetary Sciences', 'Physics and Astronomy'],
    'Department of Geography': ['Social Sciences', 'Earth and Planetary Sciences'],
    'Department of Biochemistry': ['Biochemistry, Genetics and Molecular Biology', 'Medicine'],
    'Department of Molecular and Human Genetics': ['Biochemistry, Genetics and Molecular Biology', 'Medicine'],
    'Department of Biotechnology': ['Biochemistry, Genetics and Molecular Biology', 'Chemical Engineering'],
    'Institute of Science (General)': ['Physics and Astronomy', 'Chemistry', 'Agricultural and Biological Sciences'],
    
    # Medical Sciences
    'Department of Medicine': ['Medicine'],
    'Department of Surgery': ['Medicine'],
    'Department of Pediatrics': ['Medicine'],
    'Department of Pharmacology': ['Pharmacology, Toxicology and Pharmaceutics', 'Medicine'],
    'Department of Pathology': ['Medicine', 'Biochemistry, Genetics and Molecular Biology'],
    'Department of Microbiology': ['Immunology and Microbiology', 'Medicine'],
    'Department of Cardiology': ['Medicine'],
    'Department of Neurology': ['Neuroscience', 'Medicine'],
    'Department of Neurosurgery': ['Neuroscience', 'Medicine'],
    'Department of Radiodiagnosis': ['Medicine'],
    'Department of Radiotherapy and Radiation Medicine': ['Medicine'],
    'Department of Psychiatry': ['Psychology', 'Medicine'],
    'Department of Obstetrics and Gynaecology': ['Medicine'],
    'Department of Orthopaedics': ['Medicine'],
    'Department of Ophthalmology': ['Medicine'],
    'Department of ENT': ['Medicine'],
    'Department of Dermatology and Venereology': ['Medicine'],
    'Department of Anatomy': ['Medicine', 'Biochemistry, Genetics and Molecular Biology'],
    'Department of Physiology': ['Medicine', 'Neuroscience'],
    'Department of Forensic Medicine': ['Medicine'],
    'Department of Nephrology': ['Medicine'],
    'Department of Gastroenterology': ['Medicine'],
    'Department of Endocrinology and Metabolism': ['Medicine'],
    'Department of Surgical Oncology': ['Medicine'],
    'Department of Community Medicine': ['Medicine', 'Health Professions'],
    'Department of Anesthesiology': ['Medicine'],
    'Department of Dentistry': ['Dentistry'],
    'College of Nursing': ['Nursing'],
    'Institute of Medical Sciences (General)': ['Medicine', 'Immunology and Microbiology'],
    
    # Ayurveda
    'Department of Dravyaguna': ['Pharmacology, Toxicology and Pharmaceutics', 'Medicine'],
    'Department of Rasa Shastra and Bhaishajya Kalpana': ['Pharmacology, Toxicology and Pharmaceutics', 'Chemistry'],
    'Department of Kayachikitsa': ['Medicine'],
    'Department of Shalya Tantra': ['Medicine'],
    'Department of Kriya Sharir': ['Medicine', 'Agricultural and Biological Sciences'],
    'Department of Rachana Sharir': ['Medicine'],
    'Department of Prasuti Tantra': ['Medicine'],
    'Department of Kaumarbhritya': ['Medicine'],
    'Department of Shalakya Tantra': ['Medicine'],
    'Department of Siddhanta Darshan': ['Arts and Humanities', 'Medicine'],
    'Department of Swasthavritta and Yoga': ['Health Professions', 'Medicine'],
    'Faculty of Ayurveda (General)': ['Medicine', 'Pharmacology, Toxicology and Pharmaceutics'],
    
    # Agricultural Sciences
    'Department of Agronomy': ['Agricultural and Biological Sciences'],
    'Department of Genetics and Plant Breeding': ['Agricultural and Biological Sciences', 'Biochemistry, Genetics and Molecular Biology'],
    'Department of Soil Science and Agricultural Chemistry': ['Agricultural and Biological Sciences', 'Environmental Science'],
    'Department of Horticulture': ['Agricultural and Biological Sciences'],
    'Department of Plant Pathology': ['Agricultural and Biological Sciences', 'Immunology and Microbiology'],
    'Department of Entomology and Agricultural Zoology': ['Agricultural and Biological Sciences'],
    'Department of Agricultural Economics': ['Economics, Econometrics and Finance', 'Agricultural and Biological Sciences'],
    'Department of Agricultural Engineering': ['Engineering', 'Agricultural and Biological Sciences'],
    'Department of Extension Education': ['Social Sciences', 'Agricultural and Biological Sciences'],
    'Department of Animal Husbandry and Dairying': ['Veterinary', 'Agricultural and Biological Sciences'],
    'Department of Plant Physiology': ['Agricultural and Biological Sciences', 'Biochemistry, Genetics and Molecular Biology'],
    'Institute of Agricultural Sciences (General)': ['Agricultural and Biological Sciences'],
    
    # Environment
    'Institute of Environment and Sustainable Development': ['Environmental Science', 'Earth and Planetary Sciences'],
    
    # Arts and Humanities
    'Department of History': ['Arts and Humanities'],
    'Department of Philosophy and Religion': ['Arts and Humanities'],
    'Department of Sanskrit': ['Arts and Humanities'],
    'Department of English': ['Arts and Humanities'],
    'Department of Hindi': ['Arts and Humanities'],
    'Department of Ancient Indian History, Culture and Archaeology (AIHC)': ['Arts and Humanities', 'Social Sciences'],
    'Department of Linguistics': ['Arts and Humanities', 'Social Sciences'],
    'Department of Library and Information Science': ['Social Sciences', 'Computer Science'],
    'Department of Pali and Buddhist Studies': ['Arts and Humanities'],
    'Department of French Studies': ['Arts and Humanities'],
    'Faculty of Arts (General)': ['Arts and Humanities'],
    
    # Social Sciences
    'Department of Economics': ['Economics, Econometrics and Finance', 'Social Sciences'],
    'Department of Political Science': ['Social Sciences'],
    'Department of Sociology': ['Social Sciences'],
    'Department of Psychology': ['Psychology', 'Social Sciences'],
    'Centre for the Study of Social Exclusion and Inclusive Policy': ['Social Sciences'],
    'Faculty of Social Sciences (General)': ['Social Sciences'],
    
    # Management & Commerce
    'Faculty of Commerce': ['Business, Management and Accounting', 'Economics, Econometrics and Finance'],
    'Institute of Management Studies': ['Business, Management and Accounting', 'Decision Sciences'],
    
    # Law & Education
    'Faculty of Law': ['Social Sciences'],
    'Faculty of Education': ['Social Sciences'],
    
    # Performing & Visual Arts
    'Faculty of Performing Arts': ['Arts and Humanities'],
    'Faculty of Visual Arts': ['Arts and Humanities'],
    
    # Engineering / Tech
    'Department of Metallurgical Engineering': ['Materials Science', 'Engineering'],
    'Department of Ceramic Engineering': ['Materials Science', 'Engineering'],
    'Department of Chemical Engineering': ['Chemical Engineering', 'Chemistry'],
    'Department of Mining Engineering': ['Engineering', 'Earth and Planetary Sciences'],
    'Department of Mechanical Engineering': ['Engineering'],
    'Department of Electrical Engineering': ['Engineering', 'Energy'],
    'Department of Electronics Engineering': ['Engineering', 'Computer Science'],
    'Department of Civil Engineering': ['Engineering', 'Environmental Science'],
    'School of Materials Science and Technology': ['Materials Science', 'Physics and Astronomy', 'Chemistry'],
    'School of Biochemical Engineering': ['Chemical Engineering', 'Biochemistry, Genetics and Molecular Biology'],
    'School of Biomedical Engineering': ['Engineering', 'Medicine']
}

SUBJECT_TO_DOMAIN = {
    'Physics and Astronomy': 'Physical Sciences & Materials',
    'Materials Science': 'Physical Sciences & Materials',
    'Mathematics': 'Physical Sciences & Materials',
    'Chemistry': 'Chemical Sciences & Molecular Engineering',
    'Chemical Engineering': 'Chemical Sciences & Molecular Engineering',
    'Medicine': 'Medical & Health Sciences',
    'Pharmacology, Toxicology and Pharmaceutics': 'Medical & Health Sciences',
    'Immunology and Microbiology': 'Medical & Health Sciences',
    'Neuroscience': 'Medical & Health Sciences',
    'Dentistry': 'Medical & Health Sciences',
    'Nursing': 'Medical & Health Sciences',
    'Health Professions': 'Medical & Health Sciences',
    'Agricultural and Biological Sciences': 'Biological, Agricultural & Life Sciences',
    'Biochemistry, Genetics and Molecular Biology': 'Biological, Agricultural & Life Sciences',
    'Veterinary': 'Biological, Agricultural & Life Sciences',
    'Engineering': 'Engineering, Computing & Technology',
    'Computer Science': 'Engineering, Computing & Technology',
    'Energy': 'Engineering, Computing & Technology',
    'Decision Sciences': 'Engineering, Computing & Technology',
    'Environmental Science': 'Environmental, Earth & Climate Sciences',
    'Earth and Planetary Sciences': 'Environmental, Earth & Climate Sciences',
    'Social Sciences': 'Social Sciences, Humanities & Management',
    'Arts and Humanities': 'Social Sciences, Humanities & Management',
    'Business, Management and Accounting': 'Social Sciences, Humanities & Management',
    'Economics, Econometrics and Finance': 'Social Sciences, Humanities & Management',
    'Psychology': 'Social Sciences, Humanities & Management'
}

cur.execute("DROP TABLE IF EXISTS publication_subjects;")
cur.execute("""
    CREATE TABLE publication_subjects (
        Original_Record_ID TEXT,
        Subject_Area TEXT,
        PRIMARY KEY (Original_Record_ID, Subject_Area)
    );
""")
cur.execute("CREATE INDEX IF NOT EXISTS idx_pub_subjects_subj ON publication_subjects(Subject_Area);")

cur.execute("DROP TABLE IF EXISTS publication_domains;")
cur.execute("""
    CREATE TABLE publication_domains (
        Original_Record_ID TEXT,
        Domain_Name TEXT,
        PRIMARY KEY (Original_Record_ID, Domain_Name)
    );
""")
cur.execute("CREATE INDEX IF NOT EXISTS idx_pub_domains_dom ON publication_domains(Domain_Name);")

print("Classifying publications into Scopus Subject Areas and Research Domains...")
pub_df = pd.read_sql_query("""
    SELECT Original_Record_ID, Title, [Source title] as Journal, 
           Mapped_Departments, Mapped_Institutes, 
           [Author Keywords], [Index Keywords], Publication_Year, Cited_By_Num,
           Clean_Author_Full_Names, Dataset_Period
    FROM master_publications
""", conn)

pub_subjects_entries = []
pub_domains_entries = []

subject_stats = defaultdict(lambda: {'pubs': 0, 'cits': 0, 'years': Counter(), 'periods': Counter(), 'depts': Counter(), 'insts': Counter()})
domain_stats = defaultdict(lambda: {'pubs': 0, 'cits': 0, 'years': Counter(), 'periods': Counter(), 'depts': Counter(), 'insts': Counter(), 'keywords': Counter()})

for _, row in pub_df.iterrows():
    pid = row['Original_Record_ID']
    year = int(row['Publication_Year']) if pd.notna(row['Publication_Year']) else 2000
    cit = int(row['Cited_By_Num']) if pd.notna(row['Cited_By_Num']) else 0
    period = row['Dataset_Period']
    
    depts = [d.strip() for d in str(row['Mapped_Departments']).split(';') if d.strip()]
    insts = [i.strip() for i in str(row['Mapped_Institutes']).split(';') if i.strip()]
    
    akw = [k.strip().lower() for k in str(row['Author Keywords']).split(';') if k.strip() and k.strip().lower() != 'nan']
    ikw = [k.strip().lower() for k in str(row['Index Keywords']).split(';') if k.strip() and k.strip().lower() != 'nan']
    all_kws = akw + ikw
    
    subjs = set()
    for d in depts:
        if d in DEPT_TO_SUBJECTS:
            for s in DEPT_TO_SUBJECTS[d]:
                subjs.add(s)
                
    if not subjs:
        for inst in insts:
            if 'Medical' in inst: subjs.add('Medicine')
            elif 'Science' in inst: subjs.add('Chemistry'); subjs.add('Physics and Astronomy')
            elif 'Agricultural' in inst: subjs.add('Agricultural and Biological Sciences')
            elif 'Arts' in inst or 'Humanities' in inst: subjs.add('Arts and Humanities')
            elif 'Social' in inst: subjs.add('Social Sciences')
            elif 'Environment' in inst: subjs.add('Environmental Science')
            elif 'Commerce' in inst or 'Management' in inst: subjs.add('Business, Management and Accounting')
            
    if not subjs:
        j = str(row['Journal']).lower()
        if any(w in j for w in ['phys', 'optic', 'astron', 'nuclear']): subjs.add('Physics and Astronomy')
        elif any(w in j for w in ['chem', 'catalys']): subjs.add('Chemistry')
        elif any(w in j for w in ['med', 'clinic', 'surg', 'pediatr', 'pathol', 'canc', 'oncol', 'health']): subjs.add('Medicine')
        elif any(w in j for w in ['bio', 'botan', 'zool', 'plant', 'genet', 'ecol', 'microbiol']): subjs.add('Agricultural and Biological Sciences')
        elif any(w in j for w in ['pharm', 'drug', 'toxicol']): subjs.add('Pharmacology, Toxicology and Pharmaceutics')
        elif any(w in j for w in ['engin', 'mater', 'metall', 'ceram']): subjs.add('Materials Science'); subjs.add('Engineering')
        elif any(w in j for w in ['comput', 'inform', 'ai ', 'software']): subjs.add('Computer Science')
        elif any(w in j for w in ['environ', 'pollut', 'geol', 'geophys', 'earth']): subjs.add('Environmental Science')
        else: subjs.add('Multidisciplinary')
        
    domains = set()
    for s in subjs:
        pub_subjects_entries.append((pid, s))
        subject_stats[s]['pubs'] += 1
        subject_stats[s]['cits'] += cit
        subject_stats[s]['years'][year] += 1
        subject_stats[s]['periods'][period] += 1
        for d in depts: subject_stats[s]['depts'][d] += 1
        for i in insts: subject_stats[s]['insts'][i] += 1
        
        dom = SUBJECT_TO_DOMAIN.get(s, 'Multidisciplinary')
        domains.add(dom)
        
    for dom in domains:
        pub_domains_entries.append((pid, dom))
        domain_stats[dom]['pubs'] += 1
        domain_stats[dom]['cits'] += cit
        domain_stats[dom]['years'][year] += 1
        domain_stats[dom]['periods'][period] += 1
        for d in depts: domain_stats[dom]['depts'][d] += 1
        for i in insts: domain_stats[dom]['insts'][i] += 1
        for k in all_kws:
            if len(k) > 2 and k not in ['article', 'human', 'humans', 'animals', 'male', 'female', 'controlled study', 'nonhuman']:
                domain_stats[dom]['keywords'][k] += 1

cur.executemany("INSERT OR IGNORE INTO publication_subjects VALUES (?, ?);", pub_subjects_entries)
cur.executemany("INSERT OR IGNORE INTO publication_domains VALUES (?, ?);", pub_domains_entries)
conn.commit()

print(f"Inserted {len(pub_subjects_entries):,} publication-subject relationships.")
print(f"Inserted {len(pub_domains_entries):,} publication-domain relationships.")

# Precompute JSON summary for Subject Areas
total_unique_pubs = len(pub_df)
subjects_json = []
for s, data in sorted(subject_stats.items(), key=lambda x: x[1]['pubs'], reverse=True):
    avg_c = round(data['cits'] / data['pubs'], 2) if data['pubs'] > 0 else 0
    pct = round((data['pubs'] / total_unique_pubs) * 100, 2)
    top_depts = [{'department': k, 'count': v} for k, v in data['depts'].most_common(10)]
    top_insts = [{'institute': k, 'count': v} for k, v in data['insts'].most_common(5)]
    annual_trend = [{'year': y, 'publications': data['years'][y]} for y in sorted(data['years'].keys()) if y >= 1950]
    
    subjects_json.append({
        'subject_area': s,
        'domain': SUBJECT_TO_DOMAIN.get(s, 'Multidisciplinary'),
        'publications': int(data['pubs']),
        'citations': int(data['cits']),
        'average_citations': float(avg_c),
        'percentage_contribution': float(pct),
        'publications_p1': int(data['periods']['1903-2012']),
        'publications_p2': int(data['periods']['2013-2022']),
        'publications_p3': int(data['periods']['2023-2027']),
        'top_departments': top_depts,
        'top_institutes': top_insts,
        'annual_trend': annual_trend
    })

# Compute Subject vs Department Matrix
top_15_subjects = [s['subject_area'] for s in subjects_json[:15]]
cur.execute("""
    SELECT ps.Subject_Area, pd.Department, COUNT(*) as Pubs
    FROM publication_subjects ps
    JOIN publication_departments pd ON ps.Original_Record_ID = pd.Original_Record_ID
    WHERE pd.Department != 'Banaras Hindu University (Central / General)'
    GROUP BY ps.Subject_Area, pd.Department
    HAVING Pubs >= 20
    ORDER BY Pubs DESC;
""")
matrix_rows = cur.fetchall()
matrix_data = [{'subject_area': r[0], 'department': r[1], 'publications': int(r[2])} for r in matrix_rows if r[0] in top_15_subjects]

subject_payload = {
    'summary': {
        'total_subject_areas': len(subjects_json),
        'top_subject': subjects_json[0]['subject_area'] if subjects_json else '',
        'top_subject_pubs': subjects_json[0]['publications'] if subjects_json else 0
    },
    'subjects': subjects_json,
    'matrix': matrix_data
}

with open('data/processed/subject_analytics.json', 'w', encoding='utf-8') as f:
    json.dump(subject_payload, f, indent=2)
print("Saved data/processed/subject_analytics.json")

# Precompute JSON summary for Research Domains & Emerging Themes
domains_json = []
for d, data in sorted(domain_stats.items(), key=lambda x: x[1]['pubs'], reverse=True):
    avg_c = round(data['cits'] / data['pubs'], 2) if data['pubs'] > 0 else 0
    pct = round((data['pubs'] / total_unique_pubs) * 100, 2)
    top_kws = [{'keyword': k, 'count': v} for k, v in data['keywords'].most_common(25)]
    top_depts = [{'department': k, 'count': v} for k, v in data['depts'].most_common(10)]
    top_insts = [{'institute': k, 'count': v} for k, v in data['insts'].most_common(5)]
    annual_trend = [{'year': y, 'publications': data['years'][y]} for y in sorted(data['years'].keys()) if y >= 1950]
    
    p2 = data['periods']['2013-2022']
    p3 = data['periods']['2023-2027']
    # Annualized velocity: P2 has 10 years, P3 has ~4 active years (2023-2026/27)
    rate_p2 = p2 / 10.0
    rate_p3 = p3 / 4.0
    growth_rate = round(((rate_p3 - rate_p2) / rate_p2) * 100, 2) if rate_p2 > 0 else 0
    
    domains_json.append({
        'domain': d,
        'publications': int(data['pubs']),
        'citations': int(data['cits']),
        'average_citations': float(avg_c),
        'percentage_contribution': float(pct),
        'publications_p1': int(data['periods']['1903-2012']),
        'publications_p2': int(data['periods']['2013-2022']),
        'publications_p3': int(data['periods']['2023-2027']),
        'annual_velocity_p2': float(rate_p2),
        'annual_velocity_p3': float(rate_p3),
        'growth_rate': float(growth_rate),
        'status': 'Emerging' if growth_rate > 10 else ('Stable' if growth_rate >= -10 else 'Mature / Declining'),
        'top_keywords': top_kws,
        'top_departments': top_depts,
        'top_institutes': top_insts,
        'annual_trend': annual_trend
    })

# Compute emerging and declining research topics (specific keyword themes)
print("Identifying emerging and declining research themes...")
p2_kw = Counter()
p3_kw = Counter()
for _, row in pub_df.iterrows():
    period = row['Dataset_Period']
    akw = [k.strip().lower() for k in str(row['Author Keywords']).split(';') if k.strip() and k.strip().lower() != 'nan']
    for k in akw:
        if len(k) > 3 and k not in ['article', 'india', 'varanasi', 'study', 'analysis', 'effect', 'effects']:
            if period == '2013-2022': p2_kw[k] += 1
            elif period == '2023-2027': p3_kw[k] += 1

themes = []
for k, count_p3 in p3_kw.most_common(200):
    count_p2 = p2_kw.get(k, 0)
    rate_p2 = count_p2 / 10.0
    rate_p3 = count_p3 / 4.0
    if rate_p2 > 0:
        pct_chg = round(((rate_p3 - rate_p2) / rate_p2) * 100, 1)
    else:
        pct_chg = 100.0 if rate_p3 > 0 else 0.0
    
    status = 'Emerging' if pct_chg >= 25.0 and count_p3 >= 10 else ('Declining' if pct_chg <= -25.0 else 'Stable')
    themes.append({
        'theme': k.title(),
        'frequency_p2': count_p2,
        'frequency_p3': count_p3,
        'velocity_p2': round(rate_p2, 1),
        'velocity_p3': round(rate_p3, 1),
        'growth_pct': pct_chg,
        'status': status
    })

emerging_themes = [t for t in themes if t['status'] == 'Emerging'][:15]
declining_themes = sorted([t for t in themes if t['status'] == 'Declining'], key=lambda x: x['growth_pct'])[:15]

domain_payload = {
    'summary': {
        'total_domains': len(domains_json),
        'top_domain': domains_json[0]['domain'] if domains_json else '',
        'top_domain_pubs': domains_json[0]['publications'] if domains_json else 0
    },
    'domains': domains_json,
    'emerging_themes': emerging_themes,
    'declining_themes': declining_themes
}

with open('data/processed/domain_analytics.json', 'w', encoding='utf-8') as f:
    json.dump(domain_payload, f, indent=2)
print("Saved data/processed/domain_analytics.json")

conn.close()
print("\nPHASE 9 DATA PREPARATION COMPLETED SUCCESSFULLY!")
