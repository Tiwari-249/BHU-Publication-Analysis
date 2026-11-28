import os
import sys
import re
import sqlite3
import pandas as pd
import numpy as np
from collections import defaultdict, Counter

print("=" * 70)
print("PHASE 5: RESEARCHER IDENTIFICATION & SCIENTOMETRIC PERFORMANCE")
print("=" * 70)

db_path = os.path.join('data', 'processed', 'bhu_analytics.db')
if not os.path.exists(db_path):
    raise FileNotFoundError(f"Database not found at {db_path}!")

conn = sqlite3.connect(db_path)
print("Loading publications from database...")
df = pd.read_sql_query("""
    SELECT Original_Record_ID, Title, Publication_Year, Authors, [Author full names], [Author(s) ID], 
           [Authors with affiliations], Mapped_Departments, Mapped_Institutes, Cited_By_Num, Duplicate_Status
    FROM master_publications
""", conn)
print(f"Loaded {len(df):,} records.")

# Parse authors for each publication
pub_author_rows = []
researcher_data = defaultdict(lambda: {
    'name': '',
    'full_name': '',
    'pub_ids': [],
    'unique_pub_ids': [],
    'citations': [],
    'years': [],
    'departments': Counter(),
    'institutes': Counter(),
    'coauthors': Counter(),
    'titles': []
})

print("Extracting author profiles and affiliations...")

for idx, row in df.iterrows():
    rec_id = row['Original_Record_ID']
    title = row['Title']
    year = row['Publication_Year']
    cit = row['Cited_By_Num']
    dup_status = row['Duplicate_Status']
    is_unique = (dup_status in ['Unique', 'Duplicate_Primary'])
    
    auth_str = str(row['Authors']) if pd.notna(row['Authors']) else ''
    id_str = str(row['Author(s) ID']) if pd.notna(row['Author(s) ID']) else ''
    full_str = str(row['Author full names']) if pd.notna(row['Author full names']) else ''
    auth_aff_str = str(row['Authors with affiliations']) if pd.notna(row['Authors with affiliations']) else ''
    
    if not auth_str or auth_str.strip() in ['[No author name available]', 'nan']:
        continue
        
    names = [n.strip() for n in auth_str.split(';') if n.strip()]
    ids = [i.strip() for i in id_str.split(';') if i.strip()]
    
    # Try to extract full names
    # e.g., "Singh, J. S. (7005123456); ..."
    full_name_map = {}
    if full_str and full_str != 'nan':
        parts = [p.strip() for p in full_str.split(';') if p.strip()]
        for p in parts:
            match = re.match(r'^(.*?)(?:\s*\((\d+)\))?$', p)
            if match:
                fn = match.group(1).strip()
                fid = match.group(2)
                if fid:
                    full_name_map[fid] = fn
                    
    # Map authors to affiliations in this pub
    # Format: "Author Name, Affiliation text; ..."
    author_aff_map = {}
    if auth_aff_str and auth_aff_str != 'nan':
        aff_items = [ai.strip() for ai in auth_aff_str.split(';') if ai.strip()]
        for ai in aff_items:
            first_comma = ai.find(',')
            if first_comma != -1:
                aname = ai[:first_comma].strip()
                aaff = ai[first_comma+1:].strip()
                author_aff_map[aname.lower()] = aaff

    # Paper departments fallback
    paper_depts = [d.strip() for d in str(row['Mapped_Departments']).split(';') if d.strip()]
    paper_insts = [i.strip() for i in str(row['Mapped_Institutes']).split(';') if i.strip()]
    
    pub_author_ids_in_paper = []
    
    for i, name in enumerate(names):
        aid = ids[i] if i < len(ids) else f"NOID_{re.sub(r'[^a-z0-9]', '', name.lower())}"
        fname = full_name_map.get(aid, name)
        
        # Check affiliation for this author
        author_aff = author_aff_map.get(name.lower(), '')
        author_dept = 'Banaras Hindu University (Central / General)'
        author_inst = 'University Central'
        
        if author_aff:
            # Check against paper departments
            for pd_name in paper_depts:
                if pd_name != 'Banaras Hindu University (Central / General)':
                    short_kw = pd_name.replace('Department of ', '').replace('Institute of ', '').replace('Faculty of ', '').lower()
                    if short_kw in author_aff.lower():
                        author_dept = pd_name
                        break
        elif paper_depts:
            # Fallback to primary paper department if author has no separate affiliation string
            sub_depts = [d for d in paper_depts if d != 'Banaras Hindu University (Central / General)']
            if sub_depts:
                author_dept = sub_depts[0]
                
        pub_author_rows.append((rec_id, aid, name, fname, author_dept, i+1))
        pub_author_ids_in_paper.append(aid)
        
        # Aggregate researcher profile
        r = researcher_data[aid]
        if not r['name'] or len(name) > len(r['name']):
            r['name'] = name
        if not r['full_name'] or len(fname) > len(r['full_name']):
            r['full_name'] = fname
        r['pub_ids'].append(rec_id)
        if is_unique:
            r['unique_pub_ids'].append(rec_id)
        r['citations'].append(cit)
        if pd.notna(year):
            r['years'].append(int(year))
        if author_dept != 'Banaras Hindu University (Central / General)':
            r['departments'][author_dept] += 1
        for pi in paper_insts:
            if pi != 'University Central':
                r['institutes'][pi] += 1
        r['titles'].append((cit, title, year))

    # Track co-authorship for network
    for aid1 in pub_author_ids_in_paper:
        for aid2 in pub_author_ids_in_paper:
            if aid1 != aid2:
                researcher_data[aid1]['coauthors'][aid2] += 1

print(f"Total publication-author associations: {len(pub_author_rows):,}")
print(f"Total distinct researchers identified: {len(researcher_data):,}")

# Calculate metrics for each researcher: h-index, g-index, etc.
def compute_h_index(citations):
    sorted_cit = sorted(citations, reverse=True)
    h = 0
    for i, c in enumerate(sorted_cit):
        if c >= i + 1:
            h = i + 1
        else:
            break
    return h

def compute_g_index(citations):
    sorted_cit = sorted(citations, reverse=True)
    cum_cit = 0
    g = 0
    for i, c in enumerate(sorted_cit):
        cum_cit += c
        if cum_cit >= (i + 1) ** 2:
            g = i + 1
        else:
            break
    return g

researcher_rows = []
for aid, r in researcher_data.items():
    total_pubs = len(r['pub_ids'])
    unique_pubs = len(r['unique_pub_ids'])
    cits = r['citations']
    total_cit = sum(cits)
    avg_cit = round(total_cit / total_pubs, 2) if total_pubs > 0 else 0.0
    med_cit = float(np.median(cits)) if cits else 0.0
    h_idx = compute_h_index(cits)
    g_idx = compute_g_index(cits)
    
    primary_dept = r['departments'].most_common(1)[0][0] if r['departments'] else 'Banaras Hindu University (Central / General)'
    primary_inst = r['institutes'].most_common(1)[0][0] if r['institutes'] else 'University Central'
    
    first_yr = min(r['years']) if r['years'] else None
    last_yr = max(r['years']) if r['years'] else None
    
    # Most cited paper
    sorted_papers = sorted(r['titles'], key=lambda x: x[0], reverse=True)
    top_paper = sorted_papers[0][1] if sorted_papers else ''
    top_paper_cits = sorted_papers[0][0] if sorted_papers else 0
    
    # Frequent coauthors
    top_coauths = '; '.join([aid_c for aid_c, cnt in r['coauthors'].most_common(5)])
    
    researcher_rows.append((
        aid,
        r['name'],
        r['full_name'],
        primary_dept,
        primary_inst,
        total_pubs,
        unique_pubs,
        total_cit,
        avg_cit,
        med_cit,
        h_idx,
        g_idx,
        first_yr,
        last_yr,
        top_paper,
        top_paper_cits,
        top_coauths
    ))

print(f"Computed metrics for {len(researcher_rows):,} researchers.")

cursor = conn.cursor()

print("Writing publication_authors table to SQLite...")
cursor.execute("DROP TABLE IF EXISTS publication_authors;")
cursor.execute("""
    CREATE TABLE publication_authors (
        Original_Record_ID TEXT,
        Author_ID TEXT,
        Author_Name TEXT,
        Author_Full_Name TEXT,
        Department TEXT,
        Author_Order INTEGER
    );
""")
cursor.executemany("INSERT INTO publication_authors VALUES (?, ?, ?, ?, ?, ?);", pub_author_rows)
cursor.execute("CREATE INDEX idx_pa_rec_id ON publication_authors (Original_Record_ID);")
cursor.execute("CREATE INDEX idx_pa_aid ON publication_authors (Author_ID);")
cursor.execute("CREATE INDEX idx_pa_aname ON publication_authors (Author_Name);")

print("Writing researchers table to SQLite...")
cursor.execute("DROP TABLE IF EXISTS researchers;")
cursor.execute("""
    CREATE TABLE researchers (
        Author_ID TEXT PRIMARY KEY,
        Author_Name TEXT,
        Author_Full_Name TEXT,
        Primary_Department TEXT,
        Primary_Institute TEXT,
        Total_Publications INTEGER,
        Unique_Publications INTEGER,
        Total_Citations INTEGER,
        Average_Citations REAL,
        Median_Citations REAL,
        H_Index INTEGER,
        G_Index INTEGER,
        First_Publication_Year INTEGER,
        Last_Publication_Year INTEGER,
        Top_Cited_Publication TEXT,
        Top_Publication_Citations INTEGER,
        Top_Coauthors TEXT
    );
""")
cursor.executemany("INSERT INTO researchers VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);", researcher_rows)
cursor.execute("CREATE INDEX idx_r_pubs ON researchers (Total_Publications);")
cursor.execute("CREATE INDEX idx_r_cits ON researchers (Total_Citations);")
cursor.execute("CREATE INDEX idx_r_h ON researchers (H_Index);")
cursor.execute("CREATE INDEX idx_r_dept ON researchers (Primary_Department);")
cursor.execute("CREATE INDEX idx_r_inst ON researchers (Primary_Institute);")

conn.commit()

# Export top researchers CSV
print("\nExporting top researchers summary CSV...")
res_df = pd.DataFrame(researcher_rows, columns=[
    'Author_ID', 'Author_Name', 'Author_Full_Name', 'Primary_Department', 'Primary_Institute',
    'Total_Publications', 'Unique_Publications', 'Total_Citations', 'Average_Citations', 'Median_Citations',
    'H_Index', 'G_Index', 'First_Publication_Year', 'Last_Publication_Year', 'Top_Cited_Publication',
    'Top_Publication_Citations', 'Top_Coauthors'
]).sort_values(by='Total_Publications', ascending=False)

top_res_csv = os.path.join('data', 'processed', 'researcher_profiles.csv')
res_df.to_csv(top_res_csv, index=False)
print(f"Saved {top_res_csv} with {len(res_df):,} researcher profiles.")

print("\n--- TOP 10 RESEARCHERS BY PUBLICATIONS ---")
print(res_df[['Author_Name', 'Primary_Department', 'Total_Publications', 'Total_Citations', 'H_Index']].head(10).to_string(index=False))

print("\n--- TOP 10 RESEARCHERS BY CITATIONS ---")
print(res_df.sort_values(by='Total_Citations', ascending=False)[['Author_Name', 'Primary_Department', 'Total_Publications', 'Total_Citations', 'H_Index']].head(10).to_string(index=False))

conn.close()
print("\nPhase 5: Researcher Identification & Performance Analytics Completed Successfully!")
