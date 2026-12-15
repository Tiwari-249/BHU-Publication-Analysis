import csv
import gzip
import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
from pathlib import Path
from flask import Flask, render_template, jsonify, request, Response, send_file

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / 'data' / 'processed'
DB_PATH = PROCESSED_DIR / 'bhu_analytics.db'
COMPRESSED_DB_PATH = PROCESSED_DIR / 'bhu_analytics.db.gz'
RUNTIME_DB_PATH = Path(tempfile.gettempdir()) / 'bhu_analytics.db'
_DB_INIT_LOCK = threading.Lock()


def _resolve_db_path() -> Path:
    """Return an existing SQLite DB path, streaming compressed DB into /tmp on serverless hosts."""
    if DB_PATH.exists():
        return DB_PATH

    if RUNTIME_DB_PATH.exists() and RUNTIME_DB_PATH.stat().st_size > 0:
        return RUNTIME_DB_PATH

    with _DB_INIT_LOCK:
        if RUNTIME_DB_PATH.exists() and RUNTIME_DB_PATH.stat().st_size > 0:
            return RUNTIME_DB_PATH

        tmp_db_path = RUNTIME_DB_PATH.with_name(
            f"bhu_analytics.{os.getpid()}.{threading.get_ident()}.tmp"
        )
        try:
            if COMPRESSED_DB_PATH.exists():
                with gzip.open(COMPRESSED_DB_PATH, 'rb') as src_f, open(tmp_db_path, 'wb') as dst_f:
                    shutil.copyfileobj(src_f, dst_f, 1024 * 1024)
            else:
                yw_seed = PROCESSED_DIR / 'year_wise_tables.json'
                core_seed = PROCESSED_DIR / 'bhu_seed_tables.json.gz'
                res_csv = PROCESSED_DIR / 'researcher_profiles.csv'
                if not (core_seed.exists() and res_csv.exists()):
                    raise FileNotFoundError("SQLite database and seed archives are missing.")
                if str(BASE_DIR) not in sys.path:
                    sys.path.insert(0, str(BASE_DIR))
                from scripts.init_db import init_db
                init_db(
                    db_path=str(tmp_db_path),
                    yw_seed_path=str(yw_seed),
                    core_seed_path=str(core_seed),
                    researchers_csv_path=str(res_csv),
                )

            if not tmp_db_path.exists() or tmp_db_path.stat().st_size == 0:
                raise FileNotFoundError("SQLite database could not be initialized.")
            os.replace(tmp_db_path, RUNTIME_DB_PATH)
        finally:
            if tmp_db_path.exists():
                try:
                    tmp_db_path.unlink()
                except OSError:
                    pass

    return RUNTIME_DB_PATH


def get_db():
    resolved_path = _resolve_db_path()
    conn = sqlite3.connect(f"file:{resolved_path.as_posix()}?mode=ro", uri=True, timeout=30.0)
    conn.row_factory = sqlite3.Row
    return conn


def _write_csv_rows(headers, rows):
    """Serialize SQLite rows to UTF-8 CSV text without pandas overhead."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([row[col] for col in headers])
    return output.getvalue()

# Load precomputed aggregates for instant response
with open(os.path.join(PROCESSED_DIR, 'dashboard_aggregates.json'), 'r', encoding='utf-8') as f:
    PRECOMPUTED = json.load(f)

with open(os.path.join(PROCESSED_DIR, 'advanced_scientometrics.json'), 'r', encoding='utf-8') as f:
    ADVANCED_DATA = json.load(f)

with open(os.path.join(PROCESSED_DIR, 'collaboration_network.json'), 'r', encoding='utf-8') as f:
    NETWORK_DATA = json.load(f)

with open(os.path.join(PROCESSED_DIR, 'international_collaboration.json'), 'r', encoding='utf-8') as f:
    INTL_DATA = json.load(f)

with open(os.path.join(PROCESSED_DIR, 'indian_collaboration.json'), 'r', encoding='utf-8') as f:
    INDIAN_DATA = json.load(f)

with open(os.path.join(PROCESSED_DIR, 'subject_analytics.json'), 'r', encoding='utf-8') as f:
    SUBJECT_DATA = json.load(f)

with open(os.path.join(PROCESSED_DIR, 'domain_analytics.json'), 'r', encoding='utf-8') as f:
    DOMAIN_DATA = json.load(f)

with open(os.path.join(PROCESSED_DIR, 'year_wise_analytics.json'), 'r', encoding='utf-8') as f:
    YEAR_WISE_DATA = json.load(f)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/favicon.ico')
def favicon():
    return send_file(os.path.join(app.static_folder, 'images', 'bhu_logo.png'), mimetype='image/png')

@app.route('/api/kpis')
def get_kpis():
    return jsonify(PRECOMPUTED['kpis'])

@app.route('/api/annual_trends')
def get_annual_trends():
    dept = request.args.get('department', '').strip()
    inst = request.args.get('institute', '').strip()

    if not dept and not inst:
        return jsonify(PRECOMPUTED['annual_trends'])

    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()

        if dept:
            query = """
                SELECT mp.Publication_Year as year,
                       COUNT(DISTINCT mp.Original_Record_ID) as total_pubs,
                       SUM(mp.Cited_By_Num) as total_cits,
                       ROUND(AVG(mp.Cited_By_Num), 2) as avg_cits,
                       SUM(CASE WHEN mp.[Document Type] = 'Article' THEN 1 ELSE 0 END) as pubs_article,
                       SUM(CASE WHEN mp.[Document Type] = 'Review' THEN 1 ELSE 0 END) as pubs_review,
                       SUM(CASE WHEN mp.[Document Type] = 'Book chapter' THEN 1 ELSE 0 END) as pubs_book_chapter,
                       SUM(CASE WHEN mp.[Document Type] = 'Conference paper' THEN 1 ELSE 0 END) as pubs_conf_paper,
                       SUM(CASE WHEN mp.[Document Type] NOT IN ('Article', 'Review', 'Book chapter', 'Conference paper') THEN 1 ELSE 0 END) as pubs_other,
                       SUM(CASE WHEN mp.[Document Type] = 'Article' THEN mp.Cited_By_Num ELSE 0 END) as cits_article,
                       SUM(CASE WHEN mp.[Document Type] = 'Review' THEN mp.Cited_By_Num ELSE 0 END) as cits_review,
                       SUM(CASE WHEN mp.[Document Type] = 'Book chapter' THEN mp.Cited_By_Num ELSE 0 END) as cits_book_chapter,
                       SUM(CASE WHEN mp.[Document Type] = 'Conference paper' THEN mp.Cited_By_Num ELSE 0 END) as cits_conf_paper,
                       SUM(CASE WHEN mp.[Document Type] NOT IN ('Article', 'Review', 'Book chapter', 'Conference paper') THEN mp.Cited_By_Num ELSE 0 END) as cits_other
                FROM master_publications mp
                JOIN publication_departments pd ON mp.Original_Record_ID = pd.Original_Record_ID
                WHERE pd.Department = ? AND mp.Publication_Year IS NOT NULL
                GROUP BY mp.Publication_Year
                ORDER BY mp.Publication_Year ASC;
            """
            rows = cursor.execute(query, (dept,)).fetchall()
        else:
            query = """
                SELECT mp.Publication_Year as year,
                       COUNT(DISTINCT mp.Original_Record_ID) as total_pubs,
                       SUM(mp.Cited_By_Num) as total_cits,
                       ROUND(AVG(mp.Cited_By_Num), 2) as avg_cits,
                       SUM(CASE WHEN mp.[Document Type] = 'Article' THEN 1 ELSE 0 END) as pubs_article,
                       SUM(CASE WHEN mp.[Document Type] = 'Review' THEN 1 ELSE 0 END) as pubs_review,
                       SUM(CASE WHEN mp.[Document Type] = 'Book chapter' THEN 1 ELSE 0 END) as pubs_book_chapter,
                       SUM(CASE WHEN mp.[Document Type] = 'Conference paper' THEN 1 ELSE 0 END) as pubs_conf_paper,
                       SUM(CASE WHEN mp.[Document Type] NOT IN ('Article', 'Review', 'Book chapter', 'Conference paper') THEN 1 ELSE 0 END) as pubs_other,
                       SUM(CASE WHEN mp.[Document Type] = 'Article' THEN mp.Cited_By_Num ELSE 0 END) as cits_article,
                       SUM(CASE WHEN mp.[Document Type] = 'Review' THEN mp.Cited_By_Num ELSE 0 END) as cits_review,
                       SUM(CASE WHEN mp.[Document Type] = 'Book chapter' THEN mp.Cited_By_Num ELSE 0 END) as cits_book_chapter,
                       SUM(CASE WHEN mp.[Document Type] = 'Conference paper' THEN mp.Cited_By_Num ELSE 0 END) as cits_conf_paper,
                       SUM(CASE WHEN mp.[Document Type] NOT IN ('Article', 'Review', 'Book chapter', 'Conference paper') THEN mp.Cited_By_Num ELSE 0 END) as cits_other
                FROM master_publications mp
                JOIN publication_institutes pi ON mp.Original_Record_ID = pi.Original_Record_ID
                WHERE pi.Institute = ? AND mp.Publication_Year IS NOT NULL
                GROUP BY mp.Publication_Year
                ORDER BY mp.Publication_Year ASC;
            """
            rows = cursor.execute(query, (inst,)).fetchall()

        return jsonify([dict(r) for r in rows])
    except Exception:
        app.logger.exception("Failed to load annual trends")
        return jsonify({'error': 'Unable to load annual trends'}), 500
    finally:
        if conn is not None:
            conn.close()


@app.route('/api/three_periods')
def get_three_periods():
    return jsonify(PRECOMPUTED['three_periods'])

@app.route('/api/departments')
def get_departments():
    return jsonify(PRECOMPUTED['department_rankings'])

@app.route('/api/department/<path:dept_name>')
def get_department_detail(dept_name):
    d_info = next((d for d in PRECOMPUTED['department_rankings'] if d['Department'].lower() == dept_name.lower()), None)
    if not d_info:
        return jsonify({'error': 'Department not found'}), 404

    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()

        top_researchers = cursor.execute("""
            SELECT Author_ID, Author_Name, Author_Full_Name, Total_Publications, Total_Citations, H_Index
            FROM researchers
            WHERE Primary_Department = ?
            ORDER BY Total_Publications DESC
            LIMIT 10;
        """, (d_info['Department'],)).fetchall()

        top_pubs = cursor.execute("""
            SELECT mp.Original_Record_ID, mp.Title, mp.Authors, mp.[Source title] as Journal, 
                   mp.Publication_Year as Year, mp.Cited_By_Num as Citations, mp.Clean_DOI as DOI
            FROM master_publications mp
            JOIN publication_departments pd ON mp.Original_Record_ID = pd.Original_Record_ID
            WHERE pd.Department = ?
            ORDER BY mp.Cited_By_Num DESC
            LIMIT 10;
        """, (d_info['Department'],)).fetchall()

        collab_partners = cursor.execute("""
            SELECT 
                CASE WHEN Department_1 = ? THEN Department_2 ELSE Department_1 END as Partner_Department,
                CASE WHEN Department_1 = ? THEN Institute_2 ELSE Institute_1 END as Partner_Institute,
                Joint_Publications, Joint_Citations
            FROM department_collaboration_pairs
            WHERE Department_1 = ? OR Department_2 = ?
            ORDER BY Joint_Publications DESC
            LIMIT 10;
        """, (d_info['Department'], d_info['Department'], d_info['Department'], d_info['Department'])).fetchall()

        return jsonify({
            'summary': d_info,
            'top_researchers': [dict(r) for r in top_researchers],
            'top_publications': [dict(r) for r in top_pubs],
            'collaboration_partners': [dict(r) for r in collab_partners]
        })
    except Exception:
        app.logger.exception("Failed to load department detail for %s", dept_name)
        return jsonify({'error': 'Unable to load department details'}), 500
    finally:
        if conn is not None:
            conn.close()

@app.route('/api/institutes')
def get_institutes():
    return jsonify(PRECOMPUTED['institute_rankings'])

@app.route('/api/researchers')
def get_researchers():
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()

        search = request.args.get('search', '').strip().lower()
        dept = request.args.get('department', '').strip()
        inst = request.args.get('institute', '').strip()
        min_h = request.args.get('min_h', type=int, default=0)
        sort_by = request.args.get('sort_by', 'publications')
        page = max(1, request.args.get('page', type=int, default=1))
        limit = min(max(1, request.args.get('limit', type=int, default=20)), 100)
        offset = (page - 1) * limit

        conditions = ["1=1"]
        params = []

        if search:
            conditions.append("(LOWER(Author_Name) LIKE ? OR LOWER(Author_Full_Name) LIKE ? OR LOWER(Formatted_Full_Name) LIKE ? OR Author_ID LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%", f"%{search}%", f"%{search}%"])
        if dept:
            conditions.append("Primary_Department = ?")
            params.append(dept)
        if inst:
            conditions.append("Primary_Institute = ?")
            params.append(inst)
        if min_h > 0:
            conditions.append("H_Index >= ?")
            params.append(min_h)

        order_clause = "Total_Publications DESC, Total_Citations DESC, Author_ID ASC"
        if sort_by == 'citations':
            order_clause = "Total_Citations DESC, Total_Publications DESC, Author_ID ASC"
        elif sort_by == 'h_index':
            order_clause = "H_Index DESC, Total_Citations DESC, Author_ID ASC"
        elif sort_by == 'name':
            order_clause = "COALESCE(Formatted_Full_Name, Author_Full_Name, Author_Name) ASC, Author_ID ASC"

        where_sql = " AND ".join(conditions)
        total_count = cursor.execute(f"SELECT COUNT(*) FROM researchers WHERE {where_sql};", params).fetchone()[0]

        rows = cursor.execute(f"""
            SELECT Author_ID, 
                   COALESCE(Formatted_Full_Name, Author_Full_Name, Author_Name) as Author_Name,
                   Author_Full_Name, Formatted_Full_Name, Primary_Department, Primary_Institute,
                   Total_Publications, Unique_Publications, Total_Citations, Average_Citations,
                   H_Index, G_Index, First_Publication_Year, Last_Publication_Year,
                   Top_Cited_Publication, Top_Publication_Citations
            FROM researchers
            WHERE {where_sql}
            ORDER BY {order_clause}
            LIMIT ? OFFSET ?;
        """, params + [limit, offset]).fetchall()

        return jsonify({
            'total': total_count,
            'page': page,
            'limit': limit,
            'researchers': [dict(r) for r in rows]
        })
    except Exception:
        app.logger.exception("Failed to load researchers")
        return jsonify({'error': 'Unable to load researcher records'}), 500
    finally:
        if conn is not None:
            conn.close()

@app.route('/api/researcher/<author_id>')
def get_researcher_detail(author_id):
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()

        r_row = cursor.execute("""
            SELECT Author_ID, 
                   COALESCE(Formatted_Full_Name, Author_Full_Name, Author_Name) as Author_Name,
                   Author_Full_Name, Formatted_Full_Name, Primary_Department, Primary_Institute,
                   Total_Publications, Unique_Publications, Total_Citations, Average_Citations,
                   H_Index, G_Index, First_Publication_Year, Last_Publication_Year,
                   Top_Cited_Publication, Top_Publication_Citations
            FROM researchers WHERE Author_ID = ?;
        """, (author_id,)).fetchone()
        if not r_row:
            return jsonify({'error': 'Researcher not found'}), 404

        pubs = cursor.execute("""
            SELECT mp.Original_Record_ID, mp.Title, 
                   COALESCE(mp.Clean_Author_Full_Names, mp.Authors) as Authors,
                   mp.[Source title] as Journal, mp.Publication_Year as Year,
                   mp.Cited_By_Num as Citations, mp.Clean_DOI as DOI, mp.Mapped_Departments as Departments
            FROM master_publications mp
            JOIN publication_authors pa ON mp.Original_Record_ID = pa.Original_Record_ID
            WHERE pa.Author_ID = ?
            ORDER BY mp.Cited_By_Num DESC
            LIMIT 30;
        """, (author_id,)).fetchall()

        return jsonify({
            'profile': dict(r_row),
            'publications': [dict(p) for p in pubs]
        })
    except Exception:
        app.logger.exception("Failed to load researcher detail for %s", author_id)
        return jsonify({'error': 'Unable to load researcher profile'}), 500
    finally:
        if conn is not None:
            conn.close()

@app.route('/api/citation_tiers')
def get_citation_tiers():
    return jsonify({
        'tiers': PRECOMPUTED['citation_tiers'],
        'top_publications': PRECOMPUTED['top_publications']
    })

@app.route('/api/collaboration_network')
def get_collaboration_network():
    return jsonify(NETWORK_DATA)

@app.route('/api/collaboration_pairs')
def get_collaboration_pairs():
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        rows = cursor.execute("""
            SELECT Department_1, Institute_1, Department_2, Institute_2, Joint_Publications, Joint_Citations, Cross_Institute_Collaboration
            FROM department_collaboration_pairs
            ORDER BY Joint_Publications DESC
            LIMIT 50;
        """).fetchall()
        res = []
        for r in rows:
            cits = r['Joint_Citations']
            if isinstance(cits, bytes):
                import struct
                try:
                    cits = struct.unpack('<q', cits)[0]
                except Exception:
                    cits = 0
            res.append({
                'Department_1': r['Department_1'],
                'Institute_1': r['Institute_1'],
                'Department_2': r['Department_2'],
                'Institute_2': r['Institute_2'],
                'Joint_Publications': int(r['Joint_Publications']),
                'Joint_Citations': int(cits),
                'Cross_Institute_Collaboration': r['Cross_Institute_Collaboration']
            })
        return jsonify(res)
    except Exception:
        app.logger.exception("Failed to load collaboration pairs")
        return jsonify({'error': 'Unable to load collaboration pairs'}), 500
    finally:
        if conn is not None:
            conn.close()

# ==========================================
# INTERDEPARTMENTAL COLLABORATION DRILLDOWNS
# ==========================================
@app.route('/api/collaboration_edge')
def get_collaboration_edge_details():
    dept1 = request.args.get('dept1', '').strip()
    dept2 = request.args.get('dept2', '').strip()

    if not dept1 or not dept2:
        return jsonify({'error': 'Both dept1 and dept2 parameters are required'}), 400

    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()

        query = """
            SELECT mp.Original_Record_ID, mp.Title, 
                   COALESCE(mp.Clean_Author_Full_Names, mp.Authors) as Authors,
                   mp.[Source title] as Journal, mp.Publication_Year as Year, 
                   mp.Cited_By_Num as Citations, mp.Clean_DOI as DOI, 
                   mp.Mapped_Departments as Departments
            FROM master_publications mp
            WHERE mp.Original_Record_ID IN (
                SELECT pd1.Original_Record_ID
                FROM publication_departments pd1
                JOIN publication_departments pd2 ON pd1.Original_Record_ID = pd2.Original_Record_ID
                WHERE pd1.Department = ? AND pd2.Department = ?
            )
            ORDER BY mp.Cited_By_Num DESC;
        """
        rows = cursor.execute(query, (dept1, dept2)).fetchall()

        pubs = [dict(r) for r in rows]
        total_cits = sum(p['Citations'] or 0 for p in pubs)
        years = [p['Year'] for p in pubs if p.get('Year')]
        year_range = f"{min(years)} – {max(years)}" if years else "-"

        avg_cits = round(total_cits / len(pubs), 2) if pubs else 0

        return jsonify({
            'dept1': dept1,
            'dept2': dept2,
            'department_1': dept1,
            'department_2': dept2,
            'joint_publications_count': len(pubs),
            'joint_publications': len(pubs),
            'joint_citations': total_cits,
            'average_citations': avg_cits,
            'year_range': year_range,
            'years_range': year_range,
            'publications': pubs
        })
    except Exception:
        app.logger.exception("Failed to load collaboration edge details")
        return jsonify({'error': 'Unable to load collaboration edge details'}), 500
    finally:
        if conn is not None:
            conn.close()

@app.route('/api/department_collaboration_profile/<path:dept>')
def get_department_collaboration_profile(dept):
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()

        d_info = next((d for d in PRECOMPUTED['department_rankings'] if d['Department'].lower() == dept.lower()), None)
        institute = d_info['Institute'] if d_info else "Banaras Hindu University"
        total_pubs = (d_info.get('total_publications') or d_info.get('publication_participations', 0)) if d_info else 0

        query = """
            SELECT Department_2 as Partner_Department, Institute_2 as Partner_Institute, Joint_Publications, Joint_Citations
            FROM department_collaboration_pairs
            WHERE Department_1 = ?
            UNION
            SELECT Department_1 as Partner_Department, Institute_1 as Partner_Institute, Joint_Publications, Joint_Citations
            FROM department_collaboration_pairs
            WHERE Department_2 = ?
            ORDER BY Joint_Publications DESC;
        """
        rows = cursor.execute(query, (dept, dept)).fetchall()

        partners = []
        for r in rows:
            cits = r['Joint_Citations']
            if isinstance(cits, bytes):
                import struct
                try:
                    cits = struct.unpack('<q', cits)[0]
                except Exception:
                    cits = 0
            partners.append({
                'department': r['Partner_Department'],
                'Partner_Department': r['Partner_Department'],
                'Partner_Institute': r['Partner_Institute'],
                'joint_publications': int(r['Joint_Publications']),
                'Joint_Publications': int(r['Joint_Publications']),
                'Joint_Citations': int(cits)
            })
        total_joint_pubs = sum(p['Joint_Publications'] for p in partners)

        return jsonify({
            'department': dept,
            'institute': institute,
            'total_publications': total_pubs if total_pubs > 0 else total_joint_pubs,
            'total_partners': len(partners),
            'collaborating_department_count': len(partners),
            'collaborating_departments': partners,
            'total_joint_publications': total_joint_pubs,
            'partners': partners
        })
    except Exception:
        app.logger.exception("Failed to load department collaboration profile for %s", dept)
        return jsonify({'error': 'Unable to load department collaboration profile'}), 500
    finally:
        if conn is not None:
            conn.close()

# ==========================================
# SUBJECT AREAS ENDPOINTS
# ==========================================
@app.route('/api/subjects/summary')
def get_subjects_summary():
    return jsonify({
        'summary': SUBJECT_DATA['summary'],
        'subjects': SUBJECT_DATA['subjects']
    })

@app.route('/api/subjects/matrix')
def get_subjects_matrix():
    return jsonify(SUBJECT_DATA['matrix'])

def _query_publications_page(where_sql, params, page, limit, order_clause="mp.Cited_By_Num DESC", extra_select=""):
    """Shared read-only paginated publication query helper."""
    conn = get_db()
    try:
        cursor = conn.cursor()
        total_count = cursor.execute(
            f"SELECT COUNT(*) FROM master_publications mp WHERE {where_sql};", params
        ).fetchone()[0]
        offset = (page - 1) * limit
        rows = cursor.execute(
            f"""
            SELECT mp.Original_Record_ID, mp.Title,
                   COALESCE(mp.Clean_Author_Full_Names, mp.Authors) as Authors,
                   mp.[Source title] as Journal, mp.Publication_Year as Year,
                   mp.Cited_By_Num as Citations, mp.Clean_DOI as DOI,
                   mp.Mapped_Departments as Departments{extra_select}
            FROM master_publications mp
            WHERE {where_sql}
            ORDER BY {order_clause}
            LIMIT ? OFFSET ?;
            """,
            params + [limit, offset],
        ).fetchall()
        return total_count, [dict(r) for r in rows]
    finally:
        conn.close()


@app.route('/api/subjects/publications')
def get_subject_publications():
    try:
        subject = request.args.get('subject', '').strip()
        dept = request.args.get('department', '').strip()
        page = max(1, request.args.get('page', type=int, default=1))
        limit = min(max(1, request.args.get('limit', type=int, default=20)), 100)

        conditions = ["1=1"]
        params = []
        if subject:
            conditions.append("mp.Original_Record_ID IN (SELECT Original_Record_ID FROM publication_subjects WHERE Subject_Area = ?)")
            params.append(subject)
        if dept:
            conditions.append("mp.Original_Record_ID IN (SELECT Original_Record_ID FROM publication_departments WHERE Department = ?)")
            params.append(dept)

        total_count, pubs = _query_publications_page(" AND ".join(conditions), params, page, limit)
        return jsonify({
            'subject': subject,
            'total': total_count,
            'page': page,
            'limit': limit,
            'publications': pubs
        })
    except Exception:
        app.logger.exception("Failed to load subject publications")
        return jsonify({'error': 'Unable to load subject publications'}), 500

# ==========================================
# RESEARCH DOMAINS ENDPOINTS
# ==========================================
@app.route('/api/domains/summary')
def get_domains_summary():
    return jsonify({
        'summary': DOMAIN_DATA['summary'],
        'domains': DOMAIN_DATA['domains']
    })

@app.route('/api/domains/themes')
def get_domains_themes():
    return jsonify({
        'emerging_themes': DOMAIN_DATA.get('emerging_themes', []),
        'declining_themes': DOMAIN_DATA.get('declining_themes', []),
        'mature_stabilizing_themes': DOMAIN_DATA.get('mature_stabilizing_themes', DOMAIN_DATA.get('declining_themes', []))
    })

@app.route('/api/domains/publications')
def get_domain_publications():
    try:
        domain = request.args.get('domain', '').strip()
        theme = request.args.get('theme', '').strip()
        page = max(1, request.args.get('page', type=int, default=1))
        limit = min(max(1, request.args.get('limit', type=int, default=20)), 100)

        conditions = ["1=1"]
        params = []
        if domain:
            conditions.append("mp.Original_Record_ID IN (SELECT Original_Record_ID FROM publication_domains WHERE Domain_Name = ?)")
            params.append(domain)
        if theme:
            conditions.append("(LOWER(mp.[Author Keywords]) LIKE ? OR LOWER(mp.[Index Keywords]) LIKE ? OR LOWER(mp.Title) LIKE ?)")
            params.extend([f"%{theme.lower()}%", f"%{theme.lower()}%", f"%{theme.lower()}%"])

        total_count, pubs = _query_publications_page(" AND ".join(conditions), params, page, limit)
        return jsonify({
            'domain': domain,
            'theme': theme,
            'total': total_count,
            'page': page,
            'limit': limit,
            'publications': pubs
        })
    except Exception:
        app.logger.exception("Failed to load domain publications")
        return jsonify({'error': 'Unable to load domain publications'}), 500

@app.route('/api/advanced_scientometrics')
def get_advanced_scientometrics():
    return jsonify(ADVANCED_DATA)

@app.route('/api/document_types')
def get_document_types():
    return jsonify(PRECOMPUTED['document_types'])

# ==========================================
# INTERNATIONAL COLLABORATION ENDPOINTS
# ==========================================
@app.route('/api/international/summary')
def get_international_summary():
    return jsonify(INTL_DATA['summary'])

@app.route('/api/international/countries')
def get_international_countries():
    region = request.args.get('region', '').strip()
    search = request.args.get('search', '').strip().lower()
    
    countries = INTL_DATA['countries']
    if region:
        countries = [c for c in countries if c['region'].lower() == region.lower()]
    if search:
        countries = [c for c in countries if search in c['country'].lower() or search in c['code'].lower()]
        
    return jsonify(countries)

@app.route('/api/international/regions')
def get_international_regions():
    return jsonify(INTL_DATA['regions'])

@app.route('/api/international/network')
def get_international_network():
    # Build a Vis.js network: BHU central node + Countries
    nodes = [{
        'id': 'BHU',
        'label': 'Banaras Hindu University',
        'shape': 'hexagon',
        'size': 35,
        'color': '#800000',
        'font': { 'size': 14, 'color': '#ffffff', 'bold': True }
    }]
    edges = []
    
    region_colors = {
        'North America': '#2563eb',
        'Europe': '#7c3aed',
        'Asia': '#059669',
        'Oceania': '#d97706',
        'South America': '#ea580c',
        'Africa': '#dc2626'
    }
    
    for c in INTL_DATA['countries'][:40]:
        c_name = c['country']
        pubs = c['collaborative_publications']
        cits = c['total_citations']
        reg = c['region']
        
        nodes.append({
            'id': c_name,
            'label': c_name,
            'value': pubs,
            'color': region_colors.get(reg, '#64748b'),
            'title': f"<b>{c_name}</b> ({reg})<br>Joint Publications: {pubs:,}<br>Total Citations: {cits:,}<br>Avg Citations: {c['average_citations']}"
        })
        
        edges.append({
            'from': 'BHU',
            'to': c_name,
            'value': pubs,
            'title': f"{pubs:,} joint publications with {c_name}",
            'width': min(max(1, int(pubs / 150)), 12)
        })
        
    return jsonify({'nodes': nodes, 'edges': edges})

@app.route('/api/international/publications')
def get_international_publications():
    try:
        country = request.args.get('country', '').strip()
        region = request.args.get('region', '').strip()
        page = max(1, request.args.get('page', type=int, default=1))
        limit = min(max(1, request.args.get('limit', type=int, default=20)), 100)

        conditions = ["mp.Is_International = 1"]
        params = []
        if country:
            conditions.append("mp.Original_Record_ID IN (SELECT Original_Record_ID FROM publication_countries WHERE Country_Name = ?)")
            params.append(country)
        elif region:
            conditions.append("mp.Original_Record_ID IN (SELECT Original_Record_ID FROM publication_countries WHERE Geographical_Region = ?)")
            params.append(region)

        total_count, pubs = _query_publications_page(
            " AND ".join(conditions), params, page, limit, extra_select=", mp.[Document Type] as Document_Type"
        )
        return jsonify({'total': total_count, 'page': page, 'limit': limit, 'publications': pubs})
    except Exception:
        app.logger.exception("Failed to load international publications")
        return jsonify({'error': 'Unable to load international publications'}), 500

# ==========================================
# INDIAN UNIVERSITY COLLABORATION ENDPOINTS
# ==========================================
@app.route('/api/indian/summary')
def get_indian_summary():
    return jsonify(INDIAN_DATA['summary'])

@app.route('/api/indian/institutions')
def get_indian_institutions():
    itype = request.args.get('type', '').strip()
    state = request.args.get('state', '').strip()
    search = request.args.get('search', '').strip().lower()
    sort_by = request.args.get('sort_by', 'publications')
    page = request.args.get('page', type=int, default=1)
    limit = request.args.get('limit', type=int, default=20)
    offset = (page - 1) * limit
    
    insts = INDIAN_DATA['institutions']
    if itype:
        insts = [i for i in insts if i['institution_type'].lower() == itype.lower()]
    if state:
        insts = [i for i in insts if i['state'].lower() == state.lower()]
    if search:
        insts = [i for i in insts if search in i['institution_name'].lower() or search in i['city'].lower() or search in i['state'].lower()]
        
    if sort_by == 'citations':
        insts.sort(key=lambda x: x['total_citations'], reverse=True)
    elif sort_by == 'avg_citations':
        insts.sort(key=lambda x: x['average_citations'], reverse=True)
    else:
        insts.sort(key=lambda x: x['collaborative_publications'], reverse=True)
        
    total_count = len(insts)
    paginated = insts[offset:offset+limit]
    
    return jsonify({
        'total': total_count,
        'page': page,
        'limit': limit,
        'institutions': paginated
    })

@app.route('/api/indian/states')
def get_indian_states():
    return jsonify(INDIAN_DATA['states'])

@app.route('/api/indian/types')
def get_indian_types():
    return jsonify(INDIAN_DATA['institution_types'])

@app.route('/api/indian/network')
def get_indian_network():
    nodes = [{
        'id': 'BHU',
        'label': 'Banaras Hindu University',
        'shape': 'hexagon',
        'size': 35,
        'color': '#800000',
        'font': { 'size': 14, 'color': '#ffffff', 'bold': True }
    }]
    edges = []
    
    type_colors = {
        'Central University': '#2563eb',
        'State University': '#059669',
        'IIT / National Importance': '#d97706',
        'NIT / National Importance': '#b45309',
        'Medical Institution': '#dc2626',
        'CSIR Research Laboratory': '#7c3aed',
        'ICAR Agricultural Institute': '#16a34a',
        'Premier Research Institute': '#0891b2',
        'Deemed University': '#4f46e5',
        'Private University': '#ea580c'
    }
    
    for inst in INDIAN_DATA['institutions'][:45]:
        iname = inst['institution_name']
        pubs = inst['collaborative_publications']
        cits = inst['total_citations']
        itype = inst['institution_type']
        
        nodes.append({
            'id': iname,
            'label': iname[:28] + ('...' if len(iname) > 28 else ''),
            'value': pubs,
            'color': type_colors.get(itype, '#64748b'),
            'title': f"<b>{iname}</b><br>Type: {itype}<br>State: {inst['state']}<br>Joint Publications: {pubs:,}<br>Total Citations: {cits:,}"
        })
        
        edges.append({
            'from': 'BHU',
            'to': iname,
            'value': pubs,
            'title': f"{pubs:,} joint publications with {iname}",
            'width': min(max(1, int(pubs / 40)), 12)
        })
        
    return jsonify({'nodes': nodes, 'edges': edges})

@app.route('/api/indian/publications')
def get_indian_publications():
    try:
        institution = request.args.get('institution', '').strip()
        state = request.args.get('state', '').strip()
        page = max(1, request.args.get('page', type=int, default=1))
        limit = min(max(1, request.args.get('limit', type=int, default=20)), 100)

        conditions = ["1=1"]
        params = []
        if institution:
            conditions.append("mp.Original_Record_ID IN (SELECT Original_Record_ID FROM publication_indian_institutions WHERE Institution_Name = ?)")
            params.append(institution)
        elif state:
            conditions.append("mp.Original_Record_ID IN (SELECT Original_Record_ID FROM publication_indian_institutions WHERE State = ?)")
            params.append(state)
        else:
            conditions.append("mp.Original_Record_ID IN (SELECT Original_Record_ID FROM publication_indian_institutions)")

        total_count, pubs = _query_publications_page(
            " AND ".join(conditions), params, page, limit, extra_select=", mp.[Document Type] as Document_Type"
        )
        return jsonify({'total': total_count, 'page': page, 'limit': limit, 'publications': pubs})
    except Exception:
        app.logger.exception("Failed to load Indian collaboration publications")
        return jsonify({'error': 'Unable to load Indian collaboration publications'}), 500

# ==========================================
# CORE EXPLORER & GENERAL ENDPOINTS
# ==========================================
@app.route('/api/publications')
def get_publications():
    try:
        search = request.args.get('search', '').strip().lower()
        year_from = request.args.get('year_from', type=int)
        year_to = request.args.get('year_to', type=int)
        dept = request.args.get('department', '').strip()
        inst = request.args.get('institute', '').strip()
        doc_type = request.args.get('doc_type', '').strip()
        min_citations = request.args.get('min_citations', type=int, default=0)
        collab_type = request.args.get('collab_type', '').strip()
        dup_filter = request.args.get('dup_filter', 'unique')

        page = max(1, request.args.get('page', type=int, default=1))
        limit = min(max(1, request.args.get('limit', type=int, default=20)), 100)

        conditions = ["1=1"]
        params = []

        if dup_filter == 'unique':
            conditions.append("mp.Duplicate_Status IN ('Unique', 'Duplicate_Primary')")
        if search:
            conditions.append("(LOWER(mp.Title) LIKE ? OR LOWER(mp.Authors) LIKE ? OR LOWER(mp.Clean_DOI) LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
        if year_from:
            conditions.append("mp.Publication_Year >= ?")
            params.append(year_from)
        if year_to:
            conditions.append("mp.Publication_Year <= ?")
            params.append(year_to)
        if dept:
            conditions.append("mp.Original_Record_ID IN (SELECT Original_Record_ID FROM publication_departments WHERE Department = ?)")
            params.append(dept)
        if inst:
            conditions.append("mp.Original_Record_ID IN (SELECT Original_Record_ID FROM publication_institutes WHERE Institute = ?)")
            params.append(inst)
        if doc_type:
            conditions.append("mp.[Document Type] = ?")
            params.append(doc_type)
        if min_citations > 0:
            conditions.append("mp.Cited_By_Num >= ?")
            params.append(min_citations)
        if collab_type:
            conditions.append("mp.Collaboration_Type = ?")
            params.append(collab_type)

        sort_by = request.args.get('sort_by', 'citations')
        order_clause = "mp.Cited_By_Num DESC"
        if sort_by == 'latest':
            order_clause = "mp.Publication_Year DESC, mp.Cited_By_Num DESC"
        elif sort_by == 'oldest':
            order_clause = "mp.Publication_Year ASC"
        elif sort_by == 'title':
            order_clause = "mp.Title ASC"

        total_count, pubs = _query_publications_page(
            " AND ".join(conditions),
            params,
            page,
            limit,
            order_clause=order_clause,
            extra_select=", mp.Clean_EID as EID, mp.[Document Type] as Document_Type, mp.Mapped_Institutes as Institutes, mp.Collaboration_Type, mp.Duplicate_Status, mp.[Open Access] as Open_Access",
        )
        return jsonify({
            'total': total_count,
            'page': page,
            'limit': limit,
            'publications': pubs
        })
    except Exception:
        app.logger.exception("Failed to load publications")
        return jsonify({'error': 'Unable to load publications'}), 500

@app.route('/api/publication/<rec_id>')
def get_publication_detail(rec_id):
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        row = cursor.execute("SELECT * FROM master_publications WHERE Original_Record_ID = ?;", (rec_id,)).fetchone()
        if not row:
            return jsonify({'error': 'Publication not found'}), 404
        return jsonify(dict(row))
    except Exception:
        app.logger.exception("Failed to load publication detail for %s", rec_id)
        return jsonify({'error': 'Unable to load publication details'}), 500
    finally:
        if conn is not None:
            conn.close()

@app.route('/api/filter_options')
def get_filter_options():
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()

        depts = [r[0] for r in cursor.execute("""
            SELECT DISTINCT Department FROM publication_departments 
            WHERE Department != 'Banaras Hindu University (Central / General)'
            ORDER BY Department ASC;
        """).fetchall()]

        insts = [r[0] for r in cursor.execute("""
            SELECT DISTINCT Institute FROM publication_institutes 
            WHERE Institute != 'University Central'
            ORDER BY Institute ASC;
        """).fetchall()]

        doc_types = [r[0] for r in cursor.execute("""
            SELECT DISTINCT [Document Type] FROM master_publications 
            WHERE [Document Type] IS NOT NULL AND [Document Type] != ''
            ORDER BY [Document Type] ASC;
        """).fetchall()]

        collab_types = [r[0] for r in cursor.execute("""
            SELECT DISTINCT Collaboration_Type FROM master_publications 
            WHERE Collaboration_Type IS NOT NULL
            ORDER BY Collaboration_Type ASC;
        """).fetchall()]

        return jsonify({
            'departments': depts,
            'institutes': insts,
            'doc_types': doc_types,
            'collab_types': collab_types,
            'year_min': PRECOMPUTED['kpis']['min_year'],
            'year_max': PRECOMPUTED['kpis']['max_year']
        })
    except Exception:
        app.logger.exception("Failed to load filter options")
        return jsonify({'error': 'Unable to load filter options'}), 500
    finally:
        if conn is not None:
            conn.close()

@app.route('/api/export/csv')
def export_csv():
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()

        search = request.args.get('search', '').strip().lower()
        year_from = request.args.get('year_from', type=int)
        year_to = request.args.get('year_to', type=int)
        dept = request.args.get('department', '').strip()
        inst = request.args.get('institute', '').strip()
        doc_type = request.args.get('doc_type', '').strip()
        min_citations = request.args.get('min_citations', type=int, default=0)
        dup_filter = request.args.get('dup_filter', 'unique')

        conditions = ["1=1"]
        params = []

        if dup_filter == 'unique':
            conditions.append("Duplicate_Status IN ('Unique', 'Duplicate_Primary')")
        if search:
            conditions.append("(LOWER(Title) LIKE ? OR LOWER(Authors) LIKE ? OR LOWER(Clean_DOI) LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
        if year_from:
            conditions.append("Publication_Year >= ?")
            params.append(year_from)
        if year_to:
            conditions.append("Publication_Year <= ?")
            params.append(year_to)
        if dept:
            conditions.append("Original_Record_ID IN (SELECT Original_Record_ID FROM publication_departments WHERE Department = ?)")
            params.append(dept)
        if inst:
            conditions.append("Original_Record_ID IN (SELECT Original_Record_ID FROM publication_institutes WHERE Institute = ?)")
            params.append(inst)
        if doc_type:
            conditions.append("[Document Type] = ?")
            params.append(doc_type)
        if min_citations > 0:
            conditions.append("Cited_By_Num >= ?")
            params.append(min_citations)

        where_sql = " AND ".join(conditions)

        query = f"""
            SELECT Original_Record_ID, Title, 
                   COALESCE(Clean_Author_Full_Names, Authors) as Authors,
                   [Source title] as Journal, Publication_Year as Year,
                   Cited_By_Num as Citations, Clean_DOI as DOI, Clean_EID as EID, [Document Type] as Document_Type,
                   Mapped_Departments as Departments, Mapped_Institutes as Institutes, Collaboration_Type
            FROM master_publications
            WHERE {where_sql}
            ORDER BY Cited_By_Num DESC
            LIMIT 5000;
        """

        headers = [
            'Original_Record_ID', 'Title', 'Authors', 'Journal', 'Year',
            'Citations', 'DOI', 'EID', 'Document_Type', 'Departments',
            'Institutes', 'Collaboration_Type'
        ]
        rows = cursor.execute(query, params).fetchall()
        csv_text = _write_csv_rows(headers, rows)

        return Response(
            csv_text,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment;filename=bhu_publications_export.csv"}
        )
    except Exception:
        app.logger.exception("Failed to export publications CSV")
        return jsonify({'error': 'Unable to export CSV'}), 500
    finally:
        if conn is not None:
            conn.close()


# ==========================================
# YEAR-WISE RESEARCH OUTPUT & CITATION ANALYSIS ENDPOINTS
# ==========================================
def _query_year_wise_stats(table, unit_col, extra_cols, search_cols, exact_filters):
    """Query paginated year-wise stats consistently across academic unit levels."""
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()

        year = request.args.get('year', type=int)
        start_year = request.args.get('start_year', type=int)
        end_year = request.args.get('end_year', type=int)
        search = request.args.get('search', '').strip().lower()
        sort_by = request.args.get('sort_by', 'year_desc')
        page = max(1, request.args.get('page', type=int, default=1))
        limit = min(max(1, request.args.get('limit', type=int, default=20)), 100000)
        offset = (page - 1) * limit

        conditions = ["1=1"]
        params = []

        if year:
            conditions.append("Year = ?")
            params.append(year)
        if start_year:
            conditions.append("Year >= ?")
            params.append(start_year)
        if end_year:
            conditions.append("Year <= ?")
            params.append(end_year)

        for arg_name, col_name in exact_filters:
            val = request.args.get(arg_name, '').strip()
            if val:
                conditions.append(f"{col_name} = ?")
                params.append(val)

        if search:
            like_clauses = " OR ".join(f"LOWER({col}) LIKE ?" for col in search_cols)
            conditions.append(f"({like_clauses})")
            params.extend([f"%{search}%"] * len(search_cols))

        order_clause = f"Year DESC, Total_Publications DESC, {unit_col} ASC"
        if sort_by == 'pubs_desc':
            order_clause = f"Total_Publications DESC, Year DESC, {unit_col} ASC"
        elif sort_by == 'cits_desc':
            order_clause = f"Total_Citations DESC, Year DESC, {unit_col} ASC"
        elif sort_by == 'year_asc':
            order_clause = f"Year ASC, Total_Publications DESC, {unit_col} ASC"
        elif sort_by == 'dept_asc':
            order_clause = f"{unit_col} ASC, Year DESC"

        where_sql = " AND ".join(conditions)
        total_count = cursor.execute(
            f"SELECT COUNT(*) FROM {table} WHERE {where_sql};", params
        ).fetchone()[0]

        select_cols = ", ".join(
            ["Year", unit_col] + extra_cols + [
                "Total_Publications", "Total_Citations", "Avg_Citations",
                "Publication_Contribution_Pct", "Citation_Contribution_Pct"
            ]
        )
        rows = cursor.execute(
            f"""
            SELECT {select_cols}
            FROM {table}
            WHERE {where_sql}
            ORDER BY {order_clause}
            LIMIT ? OFFSET ?;
            """,
            params + [limit, offset],
        ).fetchall()

        return jsonify({
            'total': total_count,
            'page': page,
            'limit': limit,
            'records': [dict(r) for r in rows]
        })
    except Exception:
        app.logger.exception("Failed to query %s", table)
        return jsonify({'error': 'Unable to query year-wise records'}), 500
    finally:
        if conn is not None:
            conn.close()


@app.route('/api/year_wise/entities')
def get_year_wise_entities():
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        depts = [r[0] for r in cursor.execute(
            "SELECT DISTINCT Department FROM year_department_stats WHERE Department IS NOT NULL AND TRIM(Department) != '' ORDER BY Department ASC;"
        ).fetchall()]
        facs = [r[0] for r in cursor.execute(
            "SELECT DISTINCT Faculty FROM year_faculty_stats WHERE Faculty IS NOT NULL AND TRIM(Faculty) != '' ORDER BY Faculty ASC;"
        ).fetchall()]
        insts = [r[0] for r in cursor.execute(
            "SELECT DISTINCT Institute FROM year_institute_stats WHERE Institute IS NOT NULL AND TRIM(Institute) != '' ORDER BY Institute ASC;"
        ).fetchall()]
        return jsonify({
            'department': depts,
            'faculty': facs,
            'institute': insts
        })
    except Exception:
        app.logger.exception("Failed to load year-wise entities")
        return jsonify({'error': 'Unable to load year-wise entities'}), 500
    finally:
        if conn is not None:
            conn.close()

@app.route('/api/year_wise/summary')
def get_year_wise_summary():
    return jsonify(YEAR_WISE_DATA)

@app.route('/api/year_wise/departments')
def get_year_wise_departments():
    return _query_year_wise_stats(
        table='year_department_stats',
        unit_col='Department',
        extra_cols=['Institute', 'Faculty'],
        search_cols=['Department', 'Institute'],
        exact_filters=[('department', 'Department'), ('institute', 'Institute')],
    )

@app.route('/api/year_wise/faculties')
@app.route('/api/year_wise/facultys')
def get_year_wise_faculties():
    return _query_year_wise_stats(
        table='year_faculty_stats',
        unit_col='Faculty',
        extra_cols=[],
        search_cols=['Faculty'],
        exact_filters=[('faculty', 'Faculty')],
    )

@app.route('/api/year_wise/institutes')
def get_year_wise_institutes():
    return _query_year_wise_stats(
        table='year_institute_stats',
        unit_col='Institute',
        extra_cols=[],
        search_cols=['Institute'],
        exact_filters=[('institute', 'Institute')],
    )

@app.route('/api/year_wise/compare')
def get_year_wise_comparison():
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()

        level = request.args.get('level', 'department').strip().lower()
        units = request.args.getlist('units')
        if not units and request.args.get('unit'):
            units = [request.args.get('unit')]
        start_year = request.args.get('start_year', type=int, default=1980)
        end_year = request.args.get('end_year', type=int, default=2026)
        if start_year > end_year:
            start_year, end_year = end_year, start_year

        if level == 'faculty':
            table = 'year_faculty_stats'
            unit_col = 'Faculty'
        elif level == 'institute':
            table = 'year_institute_stats'
            unit_col = 'Institute'
        else:
            table = 'year_department_stats'
            unit_col = 'Department'

        query = f"""
            SELECT Year, {unit_col} as Unit, Total_Publications, Total_Citations
            FROM {table}
            WHERE Year BETWEEN ? AND ?
        """
        params = [start_year, end_year]
        if units:
            placeholders = ",".join(["?"] * len(units))
            query += f" AND {unit_col} IN ({placeholders})"
            params.extend(units)
        query += f" ORDER BY Year ASC, Total_Publications DESC, {unit_col} ASC;"

        rows = cursor.execute(query, params).fetchall()
        return jsonify([dict(r) for r in rows])
    except Exception:
        app.logger.exception("Failed to load year-wise comparison")
        return jsonify({'error': 'Unable to load year-wise comparison'}), 500
    finally:
        if conn is not None:
            conn.close()

@app.route('/api/export/year_wise_csv')
def export_year_wise_csv():
    conn = None
    try:
        conn = get_db()
        level = request.args.get('level', 'department').strip().lower()
        year = request.args.get('year', type=int)

        if level == 'faculty':
            table = 'year_faculty_stats'
            cols = ['Year', 'Faculty', 'Total_Publications', 'Total_Citations', 'Avg_Citations', 'Publication_Contribution_Pct', 'Citation_Contribution_Pct']
        elif level == 'institute':
            table = 'year_institute_stats'
            cols = ['Year', 'Institute', 'Total_Publications', 'Total_Citations', 'Avg_Citations', 'Publication_Contribution_Pct', 'Citation_Contribution_Pct']
        else:
            table = 'year_department_stats'
            cols = ['Year', 'Department', 'Institute', 'Faculty', 'Total_Publications', 'Total_Citations', 'Avg_Citations', 'Publication_Contribution_Pct', 'Citation_Contribution_Pct']

        query = f"SELECT {','.join(cols)} FROM {table}"
        params = []
        if year:
            query += " WHERE Year = ?"
            params.append(year)
        query += " ORDER BY Year DESC, Total_Publications DESC;"

        rows = conn.execute(query, params).fetchall()
        csv_bytes = _write_csv_rows(cols, rows).encode('utf-8')
        output = io.BytesIO(csv_bytes)
        output.seek(0)

        return send_file(
            output,
            mimetype="text/csv",
            as_attachment=True,
            download_name=f"BHU_Year_Wise_{level.capitalize()}_Performance.csv"
        )
    except Exception:
        app.logger.exception("Failed to export year-wise CSV")
        return jsonify({'error': 'Unable to export year-wise CSV'}), 500
    finally:
        if conn is not None:
            conn.close()

@app.route('/api/export/institutional_report_excel')
def export_institutional_report_excel():
    excel_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'static', 'exports', 'BHU_Organizational_Research_Performance_Report_1903_2027.xlsx'))
    if os.path.exists(excel_path):
        return send_file(
            excel_path,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="BHU_Organizational_Research_Performance_Report_1903_2027.xlsx"
        )
    return jsonify({"error": "Report not found"}), 404

@app.route('/api/export/institutional_report_docx')
def export_institutional_report_docx():
    docx_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'static', 'exports', 'BHU_Organizational_Research_Performance_Report_1903_2027.docx'))
    if os.path.exists(docx_path):
        return send_file(
            docx_path,
            mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            as_attachment=True,
            download_name="BHU_Organizational_Research_Performance_Report_1903_2027.docx"
        )
    return jsonify({"error": "Report not found"}), 404

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"Starting BHU Institutional Research Analytics Dashboard on http://0.0.0.0:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)


