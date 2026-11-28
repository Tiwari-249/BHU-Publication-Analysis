import os
import sys
import re
import json
import sqlite3
import pandas as pd
import numpy as np
from collections import defaultdict, Counter

print("=" * 70)
print("PHASE 10: EXTRACTION OF INTERNATIONAL & INDIAN COLLABORATIONS")
print("=" * 70)

sys.path.append('scripts')
from geo_and_country_rules import COUNTRY_MAPPING, INDIAN_STATES, INDIAN_INSTITUTION_RULES

db_path = os.path.join('data', 'processed', 'bhu_analytics.db')
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Load master publications
print("Loading master publications from SQLite database...")
df = pd.read_sql_query("""
    SELECT Original_Record_ID, Title, Publication_Year, Dataset_Period, Authors, [Author full names],
           [Author(s) ID], Affiliations, [Authors with affiliations], Mapped_Departments,
           Mapped_Institutes, Cited_By_Num, Duplicate_Status
    FROM master_publications
""", conn)
print(f"Loaded {len(df):,} publications.")

# Precompile regexes
compiled_inst_rules = [
    (re.compile(p, re.IGNORECASE), name, itype, city, state, lat, lon)
    for p, name, itype, city, state, lat, lon in INDIAN_INSTITUTION_RULES
]

bhu_patterns = [
    r'banaras hindu university', r'benares hindu university', r'benaras hindu university',
    r'bananas hindu university', r'\bbhu\b', r'b\.h\.u\.', r'b\. h\. u\.',
    r'kashi hindu vishwavidyalaya', r'institute of medical sciences.*varanasi',
    r'institute of science.*varanasi', r'institute of agricultural sciences.*varanasi',
    r'iit.*bhu', r'institute of technology.*bhu', r'varanasi.*india', r'vanarasi.*india'
]
bhu_regex = re.compile('|'.join(bhu_patterns), re.IGNORECASE)

# Containers
pub_countries_rows = []
pub_indian_inst_rows = []

country_stats_map = defaultdict(lambda: {
    'code': '', 'region': '', 'lat': 0.0, 'lon': 0.0,
    'pub_ids': set(), 'citations': 0, 'institutions': set(),
    'researchers': set(), 'years': [],
    'p1': 0, 'p2': 0, 'p3': 0,
    'bhu_depts': Counter(), 'bhu_insts': Counter()
})

region_stats_map = defaultdict(lambda: {
    'pub_ids': set(), 'citations': 0, 'countries': set(),
    'p1': 0, 'p2': 0, 'p3': 0
})

indian_inst_stats_map = defaultdict(lambda: {
    'type': '', 'city': '', 'state': '', 'lat': 0.0, 'lon': 0.0,
    'pub_ids': set(), 'citations': 0, 'researchers': set(),
    'years': [], 'p1': 0, 'p2': 0, 'p3': 0,
    'bhu_depts': set(), 'bhu_insts': set()
})

state_stats_map = defaultdict(lambda: {
    'pub_ids': set(), 'citations': 0, 'institutions': set(),
    'researchers': set(), 'p1': 0, 'p2': 0, 'p3': 0
})

country_dept_matrix = defaultdict(Counter)
indian_inst_dept_matrix = defaultdict(Counter)

print("Processing publications for geographical & institutional entities...")

for idx, row in df.iterrows():
    rec_id = row['Original_Record_ID']
    year = row['Publication_Year']
    period = row['Dataset_Period']
    cit = row['Cited_By_Num']
    aff_text = str(row['Affiliations']) if pd.notna(row['Affiliations']) else ''
    auth_aff_text = str(row['Authors with affiliations']) if pd.notna(row['Authors with affiliations']) else ''
    combined_aff = aff_text + '; ' + auth_aff_text
    
    bhu_depts = [d.strip() for d in str(row['Mapped_Departments']).split(';') if d.strip() and d.strip() != 'Banaras Hindu University (Central / General)']
    bhu_insts = [i.strip() for i in str(row['Mapped_Institutes']).split(';') if i.strip() and i.strip() != 'University Central']
    
    parts = [p.strip() for p in combined_aff.split(';') if p.strip()]
    
    pub_countries_in_paper = set()
    pub_indian_insts_in_paper = set()
    
    for p in parts:
        # Check country
        tokens = [t.strip() for t in p.split(',') if t.strip()]
        if tokens:
            tail = tokens[-1].lower()
            # Clean tail
            tail_clean = re.sub(r'[^a-z\s]', '', tail).strip()
            
            # Check against country mapping
            if tail_clean in COUNTRY_MAPPING:
                c_name, c_code, c_region, c_lat, c_lon = COUNTRY_MAPPING[tail_clean]
                pub_countries_in_paper.add((c_name, c_code, c_region, c_lat, c_lon))
                
                # Check for collaborating institution name (usually 2nd or 3rd token from end)
                if len(tokens) >= 2:
                    inst_candidate = tokens[-2]
                    country_stats_map[c_name]['institutions'].add(inst_candidate)
                    
            elif tail_clean == 'india' or 'india' in tail_clean:
                # Check if this Indian affiliation is NOT BHU
                if not bhu_regex.search(p):
                    # Attempt to match against standardized Indian Institution rules
                    matched_rule = False
                    for pat, iname, itype, city, state, lat, lon in compiled_inst_rules:
                        if pat.search(p):
                            pub_indian_insts_in_paper.add((iname, itype, city, state, lat, lon))
                            matched_rule = True
                            break
                            
                    if not matched_rule:
                        # Extract generic university / institute name
                        for t in tokens:
                            if re.search(r'\b(university|institute|college|centre|center|laboratory|laboratories|academy)\b', t, re.IGNORECASE):
                                clean_t = re.sub(r'\s+', ' ', t).strip()
                                if len(clean_t) > 6 and not bhu_regex.search(clean_t):
                                    # Guess state from tokens
                                    guessed_state = 'Other / Unspecified'
                                    for sname in INDIAN_STATES:
                                        if sname.lower() in p.lower():
                                            guessed_state = sname
                                            break
                                    pub_indian_insts_in_paper.add((clean_t, 'Recognized Indian Higher Education / Research Institution', 'Various', guessed_state, 20.5937, 78.9629))
                                    break

    # Record International Collaborations
    for c_name, c_code, c_region, c_lat, c_lon in pub_countries_in_paper:
        pub_countries_rows.append((rec_id, c_name, c_code, c_region, 1))
        
        c = country_stats_map[c_name]
        c['code'] = c_code
        c['region'] = c_region
        c['lat'] = c_lat
        c['lon'] = c_lon
        c['pub_ids'].add(rec_id)
        c['citations'] += cit
        if pd.notna(year): c['years'].append(int(year))
        
        if period == '1903-2012': c['p1'] += 1
        elif period == '2013-2022': c['p2'] += 1
        elif period == '2023-2027': c['p3'] += 1
        
        for bd in bhu_depts:
            c['bhu_depts'][bd] += 1
            country_dept_matrix[c_name][bd] += 1
        for bi in bhu_insts:
            c['bhu_insts'][bi] += 1
            
        # Regional tracking
        r = region_stats_map[c_region]
        r['pub_ids'].add(rec_id)
        r['citations'] += cit
        r['countries'].add(c_name)
        if period == '1903-2012': r['p1'] += 1
        elif period == '2013-2022': r['p2'] += 1
        elif period == '2023-2027': r['p3'] += 1

    # Record Indian Institutional Collaborations
    for iname, itype, city, state, lat, lon in pub_indian_insts_in_paper:
        pub_indian_inst_rows.append((rec_id, iname, itype, city, state, lat, lon))
        
        inst = indian_inst_stats_map[iname]
        inst['type'] = itype
        inst['city'] = city
        inst['state'] = state
        inst['lat'] = lat
        inst['lon'] = lon
        inst['pub_ids'].add(rec_id)
        inst['citations'] += cit
        if pd.notna(year): inst['years'].append(int(year))
        
        if period == '1903-2012': inst['p1'] += 1
        elif period == '2013-2022': inst['p2'] += 1
        elif period == '2023-2027': inst['p3'] += 1
        
        for bd in bhu_depts:
            inst['bhu_depts'].add(bd)
            indian_inst_dept_matrix[iname][bd] += 1
        for bi in bhu_insts:
            inst['bhu_insts'].add(bi)
            
        # State tracking
        st = state_stats_map[state]
        st['pub_ids'].add(rec_id)
        st['citations'] += cit
        st['institutions'].add(iname)
        if period == '1903-2012': st['p1'] += 1
        elif period == '2013-2022': st['p2'] += 1
        elif period == '2023-2027': st['p3'] += 1

print(f"\nExtracted {len(pub_countries_rows):,} country collaboration links across {len(country_stats_map)} countries.")
print(f"Extracted {len(pub_indian_inst_rows):,} Indian institutional collaboration links across {len(indian_inst_stats_map)} institutions.")

# 1. COMPILE COUNTRY COLLABORATION TABLE
country_rankings = []
total_intl_unique_pubs = len(set(r[0] for r in pub_countries_rows))

for c_name, c in country_stats_map.items():
    pubs_count = len(c['pub_ids'])
    cits_count = c['citations']
    avg_cit = round(cits_count / pubs_count, 2) if pubs_count > 0 else 0.0
    pct = round(pubs_count / total_intl_unique_pubs * 100, 2) if total_intl_unique_pubs > 0 else 0.0
    first_yr = min(c['years']) if c['years'] else None
    latest_yr = max(c['years']) if c['years'] else None
    
    growth_p2_p3 = round((c['p3'] - c['p2']) / c['p2'] * 100, 1) if c['p2'] > 0 else 0.0
    
    country_rankings.append({
        'country': c_name,
        'code': c['code'],
        'region': c['region'],
        'collaborative_publications': pubs_count,
        'total_citations': cits_count,
        'average_citations': avg_cit,
        'percentage_contribution': pct,
        'distinct_institutions': len(c['institutions']),
        'first_year': first_yr,
        'latest_year': latest_yr,
        'publications_p1': c['p1'],
        'publications_p2': c['p2'],
        'publications_p3': c['p3'],
        'growth_rate': growth_p2_p3,
        'latitude': c['lat'],
        'longitude': c['lon'],
        'top_bhu_departments': [d for d, _ in c['bhu_depts'].most_common(5)]
    })

country_rankings.sort(key=lambda x: x['collaborative_publications'], reverse=True)
print(f"\nTop 15 Countries by BHU Collaborative Publications:")
for i, c in enumerate(country_rankings[:15]):
    print(f"  {i+1:2d}. {c['country']:<25} ({c['region']:<14}) : {c['collaborative_publications']:5d} pubs | {c['total_citations']:7d} cits | Avg: {c['average_citations']:5.1f}")

# 2. COMPILE REGIONAL TABLE
regional_rankings = []
for r_name, r in region_stats_map.items():
    pubs = len(r['pub_ids'])
    cits = r['citations']
    regional_rankings.append({
        'region': r_name,
        'collaborative_publications': pubs,
        'total_citations': cits,
        'average_citations': round(cits / pubs, 2) if pubs > 0 else 0.0,
        'countries_count': len(r['countries']),
        'publications_p1': r['p1'],
        'publications_p2': r['p2'],
        'publications_p3': r['p3']
    })
regional_rankings.sort(key=lambda x: x['collaborative_publications'], reverse=True)

# 3. COMPILE INDIAN INSTITUTIONS TABLE
indian_inst_rankings = []
total_indian_collab_unique_pubs = len(set(r[0] for r in pub_indian_inst_rows))

for iname, inst in indian_inst_stats_map.items():
    pubs_count = len(inst['pub_ids'])
    cits_count = inst['citations']
    avg_cit = round(cits_count / pubs_count, 2) if pubs_count > 0 else 0.0
    pct = round(pubs_count / total_indian_collab_unique_pubs * 100, 2) if total_indian_collab_unique_pubs > 0 else 0.0
    first_yr = min(inst['years']) if inst['years'] else None
    latest_yr = max(inst['years']) if inst['years'] else None
    
    indian_inst_rankings.append({
        'institution_name': iname,
        'institution_type': inst['type'],
        'city': inst['city'],
        'state': inst['state'],
        'collaborative_publications': pubs_count,
        'total_citations': cits_count,
        'average_citations': avg_cit,
        'percentage_contribution': pct,
        'bhu_departments_count': len(inst['bhu_depts']),
        'bhu_institutes_count': len(inst['bhu_insts']),
        'first_year': first_yr,
        'latest_year': latest_yr,
        'publications_p1': inst['p1'],
        'publications_p2': inst['p2'],
        'publications_p3': inst['p3'],
        'latitude': inst['lat'],
        'longitude': inst['lon']
    })

indian_inst_rankings.sort(key=lambda x: x['collaborative_publications'], reverse=True)
print(f"\nTop 15 Indian Universities / Institutions Collaborating with BHU:")
for i, inst in enumerate(indian_inst_rankings[:15]):
    print(f"  {i+1:2d}. {inst['institution_name']:<45} ({inst['state']:<14}) : {inst['collaborative_publications']:5d} pubs | {inst['total_citations']:7d} cits | Avg: {inst['average_citations']:5.1f}")

# 4. COMPILE STATE-WISE STATS
state_rankings = []
for state, st in state_stats_map.items():
    if state == 'Other / Unspecified': continue
    pubs = len(st['pub_ids'])
    cits = st['citations']
    coords = INDIAN_STATES.get(state, (20.5937, 78.9629))
    state_rankings.append({
        'state': state,
        'collaborative_publications': pubs,
        'total_citations': cits,
        'average_citations': round(cits / pubs, 2) if pubs > 0 else 0.0,
        'institutions_count': len(st['institutions']),
        'latitude': coords[0],
        'longitude': coords[1],
        'publications_p1': st['p1'],
        'publications_p2': st['p2'],
        'publications_p3': st['p3']
    })
state_rankings.sort(key=lambda x: x['collaborative_publications'], reverse=True)

# 5. SAVE TO SQLITE DATABASE
print("\nCreating SQLite tables for international & Indian collaboration...")

cursor.execute("DROP TABLE IF EXISTS publication_countries;")
cursor.execute("""
    CREATE TABLE publication_countries (
        Original_Record_ID TEXT,
        Country_Name TEXT,
        Country_Code TEXT,
        Geographical_Region TEXT,
        Is_International INTEGER
    );
""")
cursor.executemany("INSERT INTO publication_countries VALUES (?, ?, ?, ?, ?);", pub_countries_rows)
cursor.execute("CREATE INDEX idx_pc_rec ON publication_countries (Original_Record_ID);")
cursor.execute("CREATE INDEX idx_pc_country ON publication_countries (Country_Name);")
cursor.execute("CREATE INDEX idx_pc_region ON publication_countries (Geographical_Region);")

cursor.execute("DROP TABLE IF EXISTS country_collaboration_stats;")
cursor.execute("""
    CREATE TABLE country_collaboration_stats (
        Country_Name TEXT PRIMARY KEY,
        Country_Code TEXT,
        Geographical_Region TEXT,
        Collaborative_Publications INTEGER,
        Total_Citations INTEGER,
        Average_Citations REAL,
        Percentage_Contribution REAL,
        Distinct_Institutions INTEGER,
        First_Year INTEGER,
        Latest_Year INTEGER,
        Publications_P1 INTEGER,
        Publications_P2 INTEGER,
        Publications_P3 INTEGER,
        Growth_Rate REAL,
        Latitude REAL,
        Longitude REAL
    );
""")
cursor.executemany("""
    INSERT INTO country_collaboration_stats VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
""", [
    (c['country'], c['code'], c['region'], c['collaborative_publications'], c['total_citations'],
     c['average_citations'], c['percentage_contribution'], c['distinct_institutions'],
     c['first_year'], c['latest_year'], c['publications_p1'], c['publications_p2'],
     c['publications_p3'], c['growth_rate'], c['latitude'], c['longitude'])
    for c in country_rankings
])

cursor.execute("DROP TABLE IF EXISTS publication_indian_institutions;")
cursor.execute("""
    CREATE TABLE publication_indian_institutions (
        Original_Record_ID TEXT,
        Institution_Name TEXT,
        Institution_Type TEXT,
        City TEXT,
        State TEXT,
        Latitude REAL,
        Longitude REAL
    );
""")
cursor.executemany("INSERT INTO publication_indian_institutions VALUES (?, ?, ?, ?, ?, ?, ?);", pub_indian_inst_rows)
cursor.execute("CREATE INDEX idx_pii_rec ON publication_indian_institutions (Original_Record_ID);")
cursor.execute("CREATE INDEX idx_pii_inst ON publication_indian_institutions (Institution_Name);")
cursor.execute("CREATE INDEX idx_pii_state ON publication_indian_institutions (State);")

cursor.execute("DROP TABLE IF EXISTS indian_institution_stats;")
cursor.execute("""
    CREATE TABLE indian_institution_stats (
        Institution_Name TEXT PRIMARY KEY,
        Institution_Type TEXT,
        City TEXT,
        State TEXT,
        Collaborative_Publications INTEGER,
        Total_Citations INTEGER,
        Average_Citations REAL,
        Percentage_Contribution REAL,
        BHU_Departments_Count INTEGER,
        BHU_Institutes_Count INTEGER,
        First_Year INTEGER,
        Latest_Year INTEGER,
        Publications_P1 INTEGER,
        Publications_P2 INTEGER,
        Publications_P3 INTEGER,
        Latitude REAL,
        Longitude REAL
    );
""")
cursor.executemany("""
    INSERT INTO indian_institution_stats VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
""", [
    (inst['institution_name'], inst['institution_type'], inst['city'], inst['state'],
     inst['collaborative_publications'], inst['total_citations'], inst['average_citations'],
     inst['percentage_contribution'], inst['bhu_departments_count'], inst['bhu_institutes_count'],
     inst['first_year'], inst['latest_year'], inst['publications_p1'], inst['publications_p2'],
     inst['publications_p3'], inst['latitude'], inst['longitude'])
    for inst in indian_inst_rankings
])

cursor.execute("DROP TABLE IF EXISTS indian_state_stats;")
cursor.execute("""
    CREATE TABLE indian_state_stats (
        State TEXT PRIMARY KEY,
        Collaborative_Publications INTEGER,
        Total_Citations INTEGER,
        Average_Citations REAL,
        Institutions_Count INTEGER,
        Latitude REAL,
        Longitude REAL,
        Publications_P1 INTEGER,
        Publications_P2 INTEGER,
        Publications_P3 INTEGER
    );
""")
cursor.executemany("""
    INSERT INTO indian_state_stats VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
""", [
    (s['state'], s['collaborative_publications'], s['total_citations'], s['average_citations'],
     s['institutions_count'], s['latitude'], s['longitude'],
     s['publications_p1'], s['publications_p2'], s['publications_p3'])
    for s in state_rankings
])

conn.commit()

# 6. EXPORT AGGREGATES JSON
intl_export = {
    'summary': {
        'total_international_publications': total_intl_unique_pubs,
        'total_countries': len(country_rankings),
        'total_regions': len(regional_rankings)
    },
    'countries': country_rankings,
    'regions': regional_rankings,
    'top_matrix': [
        {'country': c_name, 'departments': dict(depts.most_common(5))}
        for c_name, depts in list(country_dept_matrix.items())[:15]
    ]
}

out_intl_json = os.path.join('data', 'processed', 'international_collaboration.json')
with open(out_intl_json, 'w', encoding='utf-8') as f:
    json.dump(intl_export, f, indent=2)
print(f"Saved {out_intl_json}")

indian_export = {
    'summary': {
        'total_indian_collaborative_publications': total_indian_collab_unique_pubs,
        'total_institutions': len(indian_inst_rankings),
        'total_states': len(state_rankings)
    },
    'institutions': indian_inst_rankings,
    'states': state_rankings,
    'institution_types': [
        {'type': t, 'count': sum(1 for inst in indian_inst_rankings if inst['institution_type'] == t),
         'publications': sum(inst['collaborative_publications'] for inst in indian_inst_rankings if inst['institution_type'] == t)}
        for t in sorted(list(set(inst['institution_type'] for inst in indian_inst_rankings)))
    ]
}

out_indian_json = os.path.join('data', 'processed', 'indian_collaboration.json')
with open(out_indian_json, 'w', encoding='utf-8') as f:
    json.dump(indian_export, f, indent=2)
print(f"Saved {out_indian_json}")

conn.close()
print("\nPhase 10: International & Indian Collaboration Extraction Completed Successfully!")
