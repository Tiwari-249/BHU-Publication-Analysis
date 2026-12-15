import csv
import gc
import gzip
import json
import os
import shutil
import sqlite3
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PROCESSED_DIR = os.path.join(BASE_DIR, 'data', 'processed')
DB_PATH = os.path.join(PROCESSED_DIR, 'bhu_analytics.db')
YW_SEED_PATH = os.path.join(PROCESSED_DIR, 'year_wise_tables.json')
CORE_SEED_PATH = os.path.join(PROCESSED_DIR, 'bhu_seed_tables.json.gz')
RESEARCHERS_CSV_PATH = os.path.join(PROCESSED_DIR, 'researcher_profiles.csv')

ALL_SCHEMAS = [
    """
    CREATE TABLE IF NOT EXISTS year_department_stats (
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
    """,
    """
    CREATE TABLE IF NOT EXISTS year_faculty_stats (
        Year INTEGER,
        Faculty TEXT,
        Total_Publications INTEGER,
        Total_Citations INTEGER,
        Avg_Citations REAL,
        Publication_Contribution_Pct REAL,
        Citation_Contribution_Pct REAL,
        PRIMARY KEY (Year, Faculty)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS year_institute_stats (
        Year INTEGER,
        Institute TEXT,
        Total_Publications INTEGER,
        Total_Citations INTEGER,
        Avg_Citations REAL,
        Publication_Contribution_Pct REAL,
        Citation_Contribution_Pct REAL,
        PRIMARY KEY (Year, Institute)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS researchers (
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
        Top_Coauthors TEXT,
        Formatted_Full_Name TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS master_publications (
        "Authors" TEXT,
        "Author full names" TEXT,
        "Author(s) ID" TEXT,
        "Title" TEXT,
        "Year" INTEGER,
        "Source title" TEXT,
        "Volume" TEXT,
        "Issue" TEXT,
        "Art. No." TEXT,
        "Page start" TEXT,
        "Page end" TEXT,
        "Cited by" INTEGER,
        "DOI" TEXT,
        "Link" TEXT,
        "Affiliations" TEXT,
        "Authors with affiliations" TEXT,
        "Abstract" TEXT,
        "Author Keywords" TEXT,
        "Index Keywords" TEXT,
        "Molecular Sequence Numbers" TEXT,
        "Chemicals/CAS" TEXT,
        "Tradenames" TEXT,
        "Manufacturers" TEXT,
        "Funding Details" TEXT,
        "Funding Texts" TEXT,
        "References" TEXT,
        "Correspondence Address" TEXT,
        "Editors" TEXT,
        "Publisher" TEXT,
        "Sponsors" TEXT,
        "Conference name" TEXT,
        "Conference date" TEXT,
        "Conference location" TEXT,
        "Conference code" REAL,
        "ISSN" TEXT,
        "ISBN" TEXT,
        "CODEN" TEXT,
        "PubMed ID" REAL,
        "Language of Original Document" TEXT,
        "Abbreviated Source Title" TEXT,
        "Document Type" TEXT,
        "Publication Stage" TEXT,
        "Open Access" TEXT,
        "Source" TEXT,
        "EID" TEXT,
        "Dataset_Period" TEXT,
        "Source_Dataset" TEXT,
        "Original_Record_ID" TEXT,
        "Publication_Year" INTEGER,
        "Original_Publication_Title" TEXT,
        "Standardised_Publication_Title" TEXT,
        "Clean_DOI" TEXT,
        "Clean_EID" TEXT,
        "Duplicate_Group_ID" TEXT,
        "Duplicate_Status" TEXT,
        "Duplicate_Reason" TEXT,
        "Metadata_Completeness_Status" TEXT,
        "Cited_By_Num" INTEGER,
        "Mapped_Departments" TEXT,
        "Mapped_Institutes" TEXT,
        "Department_Count" INTEGER,
        "Institute_Count" INTEGER,
        "Is_Interdepartmental" INTEGER,
        "Is_International" INTEGER,
        "Collaboration_Type" TEXT,
        "Clean_Author_Full_Names" TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS publication_departments (
        Original_Record_ID TEXT,
        Department TEXT,
        Institute TEXT,
        Fractional_Weight REAL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS publication_institutes (
        Original_Record_ID TEXT,
        Institute TEXT,
        Fractional_Weight REAL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS publication_authors (
        Original_Record_ID TEXT,
        Author_ID TEXT,
        Author_Name TEXT,
        Author_Full_Name TEXT,
        Department TEXT,
        Author_Order INTEGER
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS publication_subjects (
        Original_Record_ID TEXT,
        Subject_Area TEXT,
        PRIMARY KEY (Original_Record_ID, Subject_Area)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS publication_domains (
        Original_Record_ID TEXT,
        Domain_Name TEXT,
        PRIMARY KEY (Original_Record_ID, Domain_Name)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS publication_countries (
        Original_Record_ID TEXT,
        Country_Name TEXT,
        Country_Code TEXT,
        Geographical_Region TEXT,
        Is_International INTEGER
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS publication_indian_institutions (
        Original_Record_ID TEXT,
        Institution_Name TEXT,
        Institution_Type TEXT,
        City TEXT,
        State TEXT,
        Latitude REAL,
        Longitude REAL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS indian_institution_stats (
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
    """,
    """
    CREATE TABLE IF NOT EXISTS indian_state_stats (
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
    """,
    """
    CREATE TABLE IF NOT EXISTS country_collaboration_stats (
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
    """,
    """
    CREATE TABLE IF NOT EXISTS department_collaboration_pairs (
        Department_1 TEXT,
        Institute_1 TEXT,
        Department_2 TEXT,
        Institute_2 TEXT,
        Joint_Publications INTEGER,
        Joint_Citations INTEGER,
        Cross_Institute_Collaboration TEXT
    );
    """
]

INDEX_STATEMENTS = [
    "CREATE INDEX IF NOT EXISTS idx_master_rec_id ON master_publications(Original_Record_ID);",
    "CREATE INDEX IF NOT EXISTS idx_master_year ON master_publications(Publication_Year);",
    "CREATE INDEX IF NOT EXISTS idx_pub_dept_id ON publication_departments(Original_Record_ID);",
    "CREATE INDEX IF NOT EXISTS idx_pub_dept_dept ON publication_departments(Department);",
    "CREATE INDEX IF NOT EXISTS idx_pub_inst_id ON publication_institutes(Original_Record_ID);",
    "CREATE INDEX IF NOT EXISTS idx_pub_inst_inst ON publication_institutes(Institute);",
    "CREATE INDEX IF NOT EXISTS idx_pub_auth_aid ON publication_authors(Author_ID);",
    "CREATE INDEX IF NOT EXISTS idx_pub_auth_id ON publication_authors(Original_Record_ID);",
    "CREATE INDEX IF NOT EXISTS idx_researchers_dept ON researchers(Primary_Department);",
    "CREATE INDEX IF NOT EXISTS idx_researchers_pubs ON researchers(Total_Publications DESC);",
    "CREATE INDEX IF NOT EXISTS idx_pub_dup_status ON master_publications(Duplicate_Status);",
    "CREATE INDEX IF NOT EXISTS idx_pub_cited ON master_publications(Cited_By_Num DESC);",
    "CREATE INDEX IF NOT EXISTS idx_yds_year ON year_department_stats(Year);",
    "CREATE INDEX IF NOT EXISTS idx_yfs_year ON year_faculty_stats(Year);",
    "CREATE INDEX IF NOT EXISTS idx_yis_year ON year_institute_stats(Year);",
]

YW_TABLE_COLUMNS = {
    'year_department_stats': [
        'Year', 'Department', 'Institute', 'Faculty',
        'Total_Publications', 'Total_Citations', 'Avg_Citations',
        'Publication_Contribution_Pct', 'Citation_Contribution_Pct'
    ],
    'year_faculty_stats': [
        'Year', 'Faculty',
        'Total_Publications', 'Total_Citations', 'Avg_Citations',
        'Publication_Contribution_Pct', 'Citation_Contribution_Pct'
    ],
    'year_institute_stats': [
        'Year', 'Institute',
        'Total_Publications', 'Total_Citations', 'Avg_Citations',
        'Publication_Contribution_Pct', 'Citation_Contribution_Pct'
    ]
}

CORE_TABLE_COLUMNS = {
    'master_publications': [
        'Original_Record_ID', 'Title', 'Year', 'Publication_Year', 'Source title',
        'Volume', 'Issue', 'Art. No.', 'Page start', 'Page end',
        'Cited by', 'Cited_By_Num', 'DOI', 'Clean_DOI', 'Clean_EID', 'Link',
        'Document Type', 'Open Access', 'Duplicate_Status', 'Author Keywords',
        'Index Keywords', 'Mapped_Departments', 'Mapped_Institutes',
        'Department_Count', 'Institute_Count', 'Is_Interdepartmental',
        'Is_International', 'Collaboration_Type', 'Authors', 'Clean_Author_Full_Names'
    ],
    'publication_departments': ['Original_Record_ID', 'Department', 'Institute', 'Fractional_Weight'],
    'publication_institutes': ['Original_Record_ID', 'Institute', 'Fractional_Weight'],
    'publication_authors': ['Original_Record_ID', 'Author_ID', 'Author_Name', 'Author_Full_Name', 'Department', 'Author_Order'],
    'publication_subjects': ['Original_Record_ID', 'Subject_Area'],
    'publication_domains': ['Original_Record_ID', 'Domain_Name'],
    'publication_countries': ['Original_Record_ID', 'Country_Name', 'Country_Code', 'Geographical_Region', 'Is_International'],
    'publication_indian_institutions': ['Original_Record_ID', 'Institution_Name', 'Institution_Type', 'City', 'State', 'Latitude', 'Longitude'],
    'indian_institution_stats': [
        'Institution_Name', 'Institution_Type', 'City', 'State',
        'Collaborative_Publications', 'Total_Citations', 'Average_Citations',
        'Percentage_Contribution', 'BHU_Departments_Count', 'BHU_Institutes_Count',
        'First_Year', 'Latest_Year', 'Publications_P1', 'Publications_P2',
        'Publications_P3', 'Latitude', 'Longitude'
    ],
    'indian_state_stats': [
        'State', 'Collaborative_Publications', 'Total_Citations', 'Average_Citations',
        'Institutions_Count', 'Latitude', 'Longitude', 'Publications_P1',
        'Publications_P2', 'Publications_P3'
    ],
    'country_collaboration_stats': [
        'Country_Name', 'Country_Code', 'Geographical_Region',
        'Collaborative_Publications', 'Total_Citations', 'Average_Citations',
        'Percentage_Contribution', 'Distinct_Institutions', 'First_Year',
        'Latest_Year', 'Publications_P1', 'Publications_P2', 'Publications_P3',
        'Growth_Rate', 'Latitude', 'Longitude'
    ],
    'department_collaboration_pairs': [
        'Department_1', 'Institute_1', 'Department_2', 'Institute_2',
        'Joint_Publications', 'Joint_Citations', 'Cross_Institute_Collaboration'
    ]
}


def format_full_name(author_full_name, author_name):
    raw = (author_full_name or author_name or '').strip()
    if ',' in raw:
        parts = [p.strip() for p in raw.split(',', 1)]
        if parts[1]:
            return f"{parts[1]} {parts[0]}"
        return parts[0]
    return raw


def export_all_seeds(db_path=DB_PATH):
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database not found at {db_path}")

    conn = sqlite3.connect(db_path, timeout=30.0)
    cursor = conn.cursor()

    payload = {}
    for table, cols in CORE_TABLE_COLUMNS.items():
        quoted = ', '.join(f'"{c}"' for c in cols)
        rows = cursor.execute(f"SELECT {quoted} FROM {table};").fetchall()
        payload[table] = [list(r) for r in rows]
        print(f"Exported {len(rows):,} rows from {table}")

    conn.close()

    os.makedirs(os.path.dirname(CORE_SEED_PATH), exist_ok=True)
    raw = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    with gzip.open(CORE_SEED_PATH, 'wb', compresslevel=9) as f:
        f.write(raw)
    print(f"Saved compressed core seed to {CORE_SEED_PATH} ({os.path.getsize(CORE_SEED_PATH):,} bytes)")


def _seed_researchers_from_csv(cursor, csv_path, batch_size=10000):
    if not os.path.exists(csv_path):
        return 0
    insert_sql = """
        INSERT OR IGNORE INTO researchers (
            Author_ID, Author_Name, Author_Full_Name, Primary_Department,
            Primary_Institute, Total_Publications, Unique_Publications,
            Total_Citations, Average_Citations, Median_Citations, H_Index,
            G_Index, First_Publication_Year, Last_Publication_Year,
            Top_Cited_Publication, Top_Publication_Citations, Top_Coauthors,
            Formatted_Full_Name
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
    """
    rows = []
    total = 0
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append((
                r.get('Author_ID'),
                r.get('Author_Name'),
                r.get('Author_Full_Name'),
                r.get('Primary_Department'),
                r.get('Primary_Institute'),
                int(float(r['Total_Publications'])) if r.get('Total_Publications') else 0,
                int(float(r['Unique_Publications'])) if r.get('Unique_Publications') else 0,
                int(float(r['Total_Citations'])) if r.get('Total_Citations') else 0,
                float(r['Average_Citations']) if r.get('Average_Citations') else 0.0,
                float(r['Median_Citations']) if r.get('Median_Citations') else 0.0,
                int(float(r['H_Index'])) if r.get('H_Index') else 0,
                int(float(r['G_Index'])) if r.get('G_Index') else 0,
                int(float(r['First_Publication_Year'])) if r.get('First_Publication_Year') else None,
                int(float(r['Last_Publication_Year'])) if r.get('Last_Publication_Year') else None,
                r.get('Top_Cited_Publication'),
                int(float(r['Top_Publication_Citations'])) if r.get('Top_Publication_Citations') else 0,
                r.get('Top_Coauthors'),
                format_full_name(r.get('Author_Full_Name'), r.get('Author_Name')),
            ))
            if len(rows) >= batch_size:
                cursor.executemany(insert_sql, rows)
                total += len(rows)
                rows.clear()
    if rows:
        cursor.executemany(insert_sql, rows)
        total += len(rows)
        rows.clear()
    return total


def init_db(db_path=DB_PATH, yw_seed_path=YW_SEED_PATH, core_seed_path=CORE_SEED_PATH, researchers_csv_path=RESEARCHERS_CSV_PATH):
    """Ensure all required SQLite tables exist and are populated if empty."""
    parent_dir = os.path.dirname(os.path.abspath(db_path))
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=60.0, isolation_level=None)
    try:
        cursor = conn.cursor()
        cursor.execute("PRAGMA busy_timeout = 60000;")
        cursor.execute("PRAGMA synchronous = OFF;")
        cursor.execute("PRAGMA journal_mode = MEMORY;")
        cursor.execute("PRAGMA temp_store = MEMORY;")
        cursor.execute("PRAGMA cache_size = -32000;")
        cursor.execute("BEGIN IMMEDIATE;")

        for ddl in ALL_SCHEMAS:
            cursor.execute(ddl)

        # 1. Seed Year-Wise tables
        if os.path.exists(yw_seed_path):
            needs_yw = any(
                cursor.execute(f"SELECT COUNT(*) FROM {t};").fetchone()[0] == 0
                for t in YW_TABLE_COLUMNS
            )
            if needs_yw:
                with open(yw_seed_path, 'r', encoding='utf-8') as f:
                    yw_data = json.load(f)
                for table, cols in YW_TABLE_COLUMNS.items():
                    if cursor.execute(f"SELECT COUNT(*) FROM {table};").fetchone()[0] == 0 and table in yw_data:
                        placeholders = ', '.join(['?'] * len(cols))
                        cursor.executemany(
                            f"INSERT OR IGNORE INTO {table} ({', '.join(cols)}) VALUES ({placeholders});",
                            yw_data[table]
                        )
                del yw_data

        # 2. Seed Researchers table from researcher_profiles.csv
        if cursor.execute("SELECT COUNT(*) FROM researchers;").fetchone()[0] == 0:
            _seed_researchers_from_csv(cursor, researchers_csv_path)

        # 3. Seed Core tables from bhu_seed_tables.json.gz
        if os.path.exists(core_seed_path):
            needs_core = any(
                cursor.execute(f"SELECT COUNT(*) FROM {t};").fetchone()[0] == 0
                for t in CORE_TABLE_COLUMNS
            )
            if needs_core:
                with gzip.open(core_seed_path, 'rb') as f:
                    raw_core_json = f.read().decode('utf-8')
                core_data = json.loads(raw_core_json)
                del raw_core_json
                for table, cols in CORE_TABLE_COLUMNS.items():
                    rows = core_data.pop(table, None)
                    if rows and cursor.execute(f"SELECT COUNT(*) FROM {table};").fetchone()[0] == 0:
                        quoted_cols = ', '.join(f'"{c}"' for c in cols)
                        placeholders = ', '.join(['?'] * len(cols))
                        cursor.executemany(
                            f"INSERT OR IGNORE INTO {table} ({quoted_cols}) VALUES ({placeholders});",
                            rows
                        )
                    del rows
                del core_data
                gc.collect()

        for idx_sql in INDEX_STATEMENTS:
            cursor.execute(idx_sql)

        cursor.execute("COMMIT;")
        cursor.execute("PRAGMA journal_mode = DELETE;")
        cursor.execute("PRAGMA synchronous = NORMAL;")
    except Exception:
        try:
            conn.execute("ROLLBACK;")
        except sqlite3.Error:
            pass
        raise
    finally:
        conn.close()


COMPRESSED_DB_PATH = os.path.join(PROCESSED_DIR, 'bhu_analytics.db.gz')


def export_compressed_db(source_db_path=DB_PATH, gz_out_path=COMPRESSED_DB_PATH):
    """Build a compact, read-only-ready gzipped SQLite image without modifying source_db_path."""
    if not os.path.exists(source_db_path):
        raise FileNotFoundError(f"Database not found at {source_db_path}")

    os.makedirs(os.path.dirname(os.path.abspath(gz_out_path)), exist_ok=True)
    tmp_db = gz_out_path + ".build.db"
    tmp_gz = gz_out_path + ".tmp"
    for p in (tmp_db, tmp_gz):
        if os.path.exists(p):
            os.remove(p)

    tables_cols = {}
    for t, cols in YW_TABLE_COLUMNS.items():
        tables_cols[t] = cols
    tables_cols['researchers'] = [
        'Author_ID', 'Author_Name', 'Author_Full_Name', 'Primary_Department',
        'Primary_Institute', 'Total_Publications', 'Unique_Publications',
        'Total_Citations', 'Average_Citations', 'Median_Citations', 'H_Index',
        'G_Index', 'First_Publication_Year', 'Last_Publication_Year',
        'Top_Cited_Publication', 'Top_Publication_Citations', 'Top_Coauthors',
        'Formatted_Full_Name'
    ]
    for t, cols in CORE_TABLE_COLUMNS.items():
        tables_cols[t] = cols

    src_uri = f"file:{os.path.abspath(source_db_path).replace(os.sep, '/')}?mode=ro"
    sconn = sqlite3.connect(src_uri, uri=True, timeout=30.0)
    dconn = sqlite3.connect(tmp_db, timeout=60.0, isolation_level=None)
    try:
        dc = dconn.cursor()
        dc.execute("PRAGMA synchronous = OFF;")
        dc.execute("PRAGMA journal_mode = MEMORY;")
        dc.execute("PRAGMA temp_store = MEMORY;")
        dc.execute("BEGIN IMMEDIATE;")
        for ddl in ALL_SCHEMAS:
            dc.execute(ddl)

        for table, cols in tables_cols.items():
            quoted = ', '.join(f'"{c}"' for c in cols)
            placeholders = ', '.join(['?'] * len(cols))
            rows = sconn.execute(f"SELECT {quoted} FROM [{table}];").fetchall()
            dc.executemany(f"INSERT INTO [{table}] ({quoted}) VALUES ({placeholders});", rows)
            print(f"Packaged {len(rows):,} rows from {table}")

        for idx_sql in INDEX_STATEMENTS:
            dc.execute(idx_sql)
        dc.execute("COMMIT;")
        dc.execute("PRAGMA journal_mode = DELETE;")
        dc.execute("VACUUM;")
    finally:
        dconn.close()
        sconn.close()

    try:
        with open(tmp_db, 'rb') as src_f, gzip.open(tmp_gz, 'wb', compresslevel=6) as dst_f:
            shutil.copyfileobj(src_f, dst_f, 1024 * 1024)
        os.replace(tmp_gz, gz_out_path)
        print(f"Saved compressed SQLite image to {gz_out_path} ({os.path.getsize(gz_out_path):,} bytes)")
    finally:
        for p in (tmp_db, tmp_gz):
            if os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass


if __name__ == '__main__':
    if '--export-db-gz' in sys.argv:
        export_compressed_db()
    elif '--export' in sys.argv:
        export_all_seeds()
    else:
        init_db()
        print(f"Initialized all SQLite tables in {DB_PATH}")
