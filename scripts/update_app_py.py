import re

with open('app/app.py', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Load YEAR_WISE_DATA
target_load = """with open(os.path.join(PROCESSED_DIR, 'domain_analytics.json'), 'r', encoding='utf-8') as f:
    DOMAIN_DATA = json.load(f)"""

replacement_load = """with open(os.path.join(PROCESSED_DIR, 'domain_analytics.json'), 'r', encoding='utf-8') as f:
    DOMAIN_DATA = json.load(f)

with open(os.path.join(PROCESSED_DIR, 'year_wise_analytics.json'), 'r', encoding='utf-8') as f:
    YEAR_WISE_DATA = json.load(f)"""

if target_load in code and "YEAR_WISE_DATA" not in code:
    code = code.replace(target_load, replacement_load)
    print("Added YEAR_WISE_DATA load.")

# 2. Add Year-Wise endpoints before `@app.route('/api/advanced_scientometrics')` or at the end
endpoints_code = """
# ==========================================
# YEAR-WISE RESEARCH OUTPUT & CITATION ANALYSIS ENDPOINTS
# ==========================================
@app.route('/api/year_wise/summary')
def get_year_wise_summary():
    return jsonify(YEAR_WISE_DATA)

@app.route('/api/year_wise/departments')
def get_year_wise_departments():
    conn = get_db()
    cursor = conn.cursor()
    
    year = request.args.get('year', type=int)
    start_year = request.args.get('start_year', type=int)
    end_year = request.args.get('end_year', type=int)
    dept = request.args.get('department', '').strip()
    inst = request.args.get('institute', '').strip()
    search = request.args.get('search', '').strip().lower()
    sort_by = request.args.get('sort_by', 'year_desc')
    page = request.args.get('page', type=int, default=1)
    limit = request.args.get('limit', type=int, default=20)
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
    if dept:
        conditions.append("Department = ?")
        params.append(dept)
    if inst:
        conditions.append("Institute = ?")
        params.append(inst)
    if search:
        conditions.append("(LOWER(Department) LIKE ? OR LOWER(Institute) LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])
        
    order_clause = "Year DESC, Total_Publications DESC"
    if sort_by == 'pubs_desc':
        order_clause = "Total_Publications DESC"
    elif sort_by == 'cits_desc':
        order_clause = "Total_Citations DESC"
    elif sort_by == 'year_asc':
        order_clause = "Year ASC, Total_Publications DESC"
    elif sort_by == 'dept_asc':
        order_clause = "Department ASC, Year DESC"
        
    where_sql = " AND ".join(conditions)
    total_count = cursor.execute(f"SELECT COUNT(*) FROM year_department_stats WHERE {where_sql};", params).fetchone()[0]
    
    rows = cursor.execute(f\"\"\"
        SELECT Year, Department, Institute, Faculty, Total_Publications, Total_Citations, 
               Avg_Citations, Publication_Contribution_Pct, Citation_Contribution_Pct
        FROM year_department_stats
        WHERE {where_sql}
        ORDER BY {order_clause}
        LIMIT ? OFFSET ?;
    \"\"\", params + [limit, offset]).fetchall()
    conn.close()
    
    return jsonify({
        'total': total_count,
        'page': page,
        'limit': limit,
        'records': [dict(r) for r in rows]
    })

@app.route('/api/year_wise/faculties')
def get_year_wise_faculties():
    conn = get_db()
    cursor = conn.cursor()
    
    year = request.args.get('year', type=int)
    start_year = request.args.get('start_year', type=int)
    end_year = request.args.get('end_year', type=int)
    fac = request.args.get('faculty', '').strip()
    search = request.args.get('search', '').strip().lower()
    sort_by = request.args.get('sort_by', 'year_desc')
    page = request.args.get('page', type=int, default=1)
    limit = request.args.get('limit', type=int, default=20)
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
    if fac:
        conditions.append("Faculty = ?")
        params.append(fac)
    if search:
        conditions.append("LOWER(Faculty) LIKE ?")
        params.append(f"%{search}%")
        
    order_clause = "Year DESC, Total_Publications DESC"
    if sort_by == 'pubs_desc':
        order_clause = "Total_Publications DESC"
    elif sort_by == 'cits_desc':
        order_clause = "Total_Citations DESC"
    elif sort_by == 'year_asc':
        order_clause = "Year ASC, Total_Publications DESC"
        
    where_sql = " AND ".join(conditions)
    total_count = cursor.execute(f"SELECT COUNT(*) FROM year_faculty_stats WHERE {where_sql};", params).fetchone()[0]
    
    rows = cursor.execute(f\"\"\"
        SELECT Year, Faculty, Total_Publications, Total_Citations, 
               Avg_Citations, Publication_Contribution_Pct, Citation_Contribution_Pct
        FROM year_faculty_stats
        WHERE {where_sql}
        ORDER BY {order_clause}
        LIMIT ? OFFSET ?;
    \"\"\", params + [limit, offset]).fetchall()
    conn.close()
    
    return jsonify({
        'total': total_count,
        'page': page,
        'limit': limit,
        'records': [dict(r) for r in rows]
    })

@app.route('/api/year_wise/institutes')
def get_year_wise_institutes():
    conn = get_db()
    cursor = conn.cursor()
    
    year = request.args.get('year', type=int)
    start_year = request.args.get('start_year', type=int)
    end_year = request.args.get('end_year', type=int)
    inst = request.args.get('institute', '').strip()
    search = request.args.get('search', '').strip().lower()
    sort_by = request.args.get('sort_by', 'year_desc')
    page = request.args.get('page', type=int, default=1)
    limit = request.args.get('limit', type=int, default=20)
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
    if inst:
        conditions.append("Institute = ?")
        params.append(inst)
    if search:
        conditions.append("LOWER(Institute) LIKE ?")
        params.append(f"%{search}%")
        
    order_clause = "Year DESC, Total_Publications DESC"
    if sort_by == 'pubs_desc':
        order_clause = "Total_Publications DESC"
    elif sort_by == 'cits_desc':
        order_clause = "Total_Citations DESC"
    elif sort_by == 'year_asc':
        order_clause = "Year ASC, Total_Publications DESC"
        
    where_sql = " AND ".join(conditions)
    total_count = cursor.execute(f"SELECT COUNT(*) FROM year_institute_stats WHERE {where_sql};", params).fetchone()[0]
    
    rows = cursor.execute(f\"\"\"
        SELECT Year, Institute, Total_Publications, Total_Citations, 
               Avg_Citations, Publication_Contribution_Pct, Citation_Contribution_Pct
        FROM year_institute_stats
        WHERE {where_sql}
        ORDER BY {order_clause}
        LIMIT ? OFFSET ?;
    \"\"\", params + [limit, offset]).fetchall()
    conn.close()
    
    return jsonify({
        'total': total_count,
        'page': page,
        'limit': limit,
        'records': [dict(r) for r in rows]
    })

@app.route('/api/year_wise/compare')
def get_year_wise_comparison():
    conn = get_db()
    cursor = conn.cursor()
    
    level = request.args.get('level', 'department').strip().lower()
    units = request.args.getlist('units')
    if not units and request.args.get('unit'):
        units = [request.args.get('unit')]
    start_year = request.args.get('start_year', type=int, default=1980)
    end_year = request.args.get('end_year', type=int, default=2026)
    
    if level == 'faculty':
        table = 'year_faculty_stats'
        unit_col = 'Faculty'
    elif level == 'institute':
        table = 'year_institute_stats'
        unit_col = 'Institute'
    else:
        table = 'year_department_stats'
        unit_col = 'Department'
        
    query = f\"\"\"
        SELECT Year, {unit_col} as Unit, Total_Publications, Total_Citations
        FROM {table}
        WHERE Year BETWEEN ? AND ?
    \"\"\"
    params = [start_year, end_year]
    if units:
        placeholders = ",".join(["?"] * len(units))
        query += f" AND {unit_col} IN ({placeholders})"
        params.extend(units)
    query += f" ORDER BY Year ASC, Total_Publications DESC;"
    
    rows = cursor.execute(query, params).fetchall()
    conn.close()
    
    return jsonify([dict(r) for r in rows])

@app.route('/api/export/year_wise_csv')
def export_year_wise_csv():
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
    
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    
    output = io.BytesIO()
    df.to_csv(output, index=False, encoding='utf-8')
    output.seek(0)
    
    return send_file(
        output,
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"BHU_Year_Wise_{level.capitalize()}_Performance.csv"
    )
"""

if "@app.route('/api/year_wise/summary')" not in code:
    code += "\n" + endpoints_code
    print("Added Year-Wise endpoints.")

with open('app/app.py', 'w', encoding='utf-8') as f:
    f.write(code)

print("Updated app/app.py successfully.")
