import json
import os
import sqlite3
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PROCESSED_DIR = os.path.join(BASE_DIR, 'data', 'processed')
DB_PATH = os.path.join(PROCESSED_DIR, 'bhu_analytics.db')
SEED_PATH = os.path.join(PROCESSED_DIR, 'year_wise_tables.json')

TABLE_SCHEMAS = {
    'year_department_stats': """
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
    'year_faculty_stats': """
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
    'year_institute_stats': """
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
    """
}

TABLE_COLUMNS = {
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


def export_seed_data(db_path=DB_PATH, seed_path=SEED_PATH):
    """Export year-wise tables from the local SQLite database to a compact JSON seed."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database not found at {db_path}")

    conn = sqlite3.connect(db_path, timeout=30.0)
    cursor = conn.cursor()
    payload = {}
    for table, cols in TABLE_COLUMNS.items():
        rows = cursor.execute(f"SELECT {', '.join(cols)} FROM {table};").fetchall()
        payload[table] = [list(r) for r in rows]
        print(f"Exported {len(rows)} rows from {table}")
    conn.close()

    os.makedirs(os.path.dirname(seed_path), exist_ok=True)
    with open(seed_path, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, separators=(',', ':'))
    print(f"Saved seed data to {seed_path} ({os.path.getsize(seed_path):,} bytes)")


def init_year_wise_db(db_path=DB_PATH, seed_path=SEED_PATH):
    """Ensure year-wise SQLite tables exist and are populated if empty."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=30.0, isolation_level=None)
    try:
        cursor = conn.cursor()
        cursor.execute("PRAGMA busy_timeout = 30000;")
        cursor.execute("BEGIN IMMEDIATE;")

        for table, ddl in TABLE_SCHEMAS.items():
            cursor.execute(ddl)

        needs_seed = any(
            cursor.execute(f"SELECT COUNT(*) FROM {table};").fetchone()[0] == 0
            for table in TABLE_COLUMNS
        )

        if needs_seed and os.path.exists(seed_path):
            with open(seed_path, 'r', encoding='utf-8') as f:
                seed_data = json.load(f)

            for table, cols in TABLE_COLUMNS.items():
                count = cursor.execute(f"SELECT COUNT(*) FROM {table};").fetchone()[0]
                if count == 0 and table in seed_data:
                    placeholders = ', '.join(['?'] * len(cols))
                    cursor.executemany(
                        f"INSERT OR IGNORE INTO {table} ({', '.join(cols)}) VALUES ({placeholders});",
                        seed_data[table]
                    )

        cursor.execute("COMMIT;")
    except Exception:
        try:
            conn.execute("ROLLBACK;")
        except sqlite3.Error:
            pass
        raise
    finally:
        conn.close()


if __name__ == '__main__':
    if '--export' in sys.argv:
        export_seed_data()
    else:
        init_year_wise_db()
        print(f"Initialized year-wise tables in {DB_PATH}")
