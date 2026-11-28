import os
import sys
import json
import sqlite3
import pandas as pd
import numpy as np
from collections import defaultdict, Counter

print("=" * 70)
print("PHASE 8: PRECOMPUTING ANALYTICAL AGGREGATES FOR WEB DASHBOARD")
print("=" * 70)

db_path = os.path.join('data', 'processed', 'bhu_analytics.db')
if not os.path.exists(db_path):
    raise FileNotFoundError(f"Database not found at {db_path}!")

conn = sqlite3.connect(db_path)

# 1. UNIVERSITY-LEVEL KPIS
print("Calculating University-Level KPIs...")
cursor = conn.cursor()

total_records = cursor.execute("SELECT COUNT(*) FROM master_publications;").fetchone()[0]
unique_pubs = cursor.execute("SELECT COUNT(*) FROM master_publications WHERE Duplicate_Status IN ('Unique', 'Duplicate_Primary');").fetchone()[0]
total_citations = cursor.execute("SELECT SUM(Cited_By_Num) FROM master_publications;").fetchone()[0]
avg_citations = round(total_citations / total_records, 2)

total_researchers = cursor.execute("SELECT COUNT(*) FROM researchers;").fetchone()[0]
total_depts = cursor.execute("SELECT COUNT(DISTINCT Department) FROM publication_departments WHERE Department != 'Banaras Hindu University (Central / General)';").fetchone()[0]
total_insts = cursor.execute("SELECT COUNT(DISTINCT Institute) FROM publication_institutes WHERE Institute != 'University Central';").fetchone()[0]

# Institutional h-index: compute on unique publications
citations_list = [r[0] for r in cursor.execute("""
    SELECT Cited_By_Num 
    FROM master_publications 
    WHERE Duplicate_Status IN ('Unique', 'Duplicate_Primary')
    ORDER BY Cited_By_Num DESC;
""").fetchall()]

inst_h_index = 0
for idx, c in enumerate(citations_list):
    if c >= idx + 1:
        inst_h_index = idx + 1
    else:
        break

median_citations = float(np.median(citations_list)) if citations_list else 0.0

zero_cit_pubs = cursor.execute("SELECT COUNT(*) FROM master_publications WHERE Cited_By_Num = 0;").fetchone()[0]
highly_cited_100 = cursor.execute("SELECT COUNT(*) FROM master_publications WHERE Cited_By_Num >= 100;").fetchone()[0]
highly_cited_500 = cursor.execute("SELECT COUNT(*) FROM master_publications WHERE Cited_By_Num >= 500;").fetchone()[0]

intl_collab_pubs = cursor.execute("SELECT COUNT(*) FROM master_publications WHERE Is_International = 1;").fetchone()[0]
interdept_collab_pubs = cursor.execute("SELECT COUNT(*) FROM master_publications WHERE Is_Interdepartmental = 1;").fetchone()[0]

oa_pubs = cursor.execute("SELECT COUNT(*) FROM master_publications WHERE [Open Access] IS NOT NULL AND [Open Access] != '' AND [Open Access] != 'nan';").fetchone()[0]

min_year = cursor.execute("SELECT MIN(Publication_Year) FROM master_publications WHERE Publication_Year IS NOT NULL;").fetchone()[0]
max_year = cursor.execute("SELECT MAX(Publication_Year) FROM master_publications WHERE Publication_Year IS NOT NULL;").fetchone()[0]
year_span = max_year - min_year + 1
avg_pubs_per_year = round(total_records / year_span, 1)

kpis = {
    'total_records': total_records,
    'unique_publications': unique_pubs,
    'total_citations': total_citations,
    'average_citations': avg_citations,
    'median_citations': median_citations,
    'institutional_h_index': inst_h_index,
    'total_researchers': total_researchers,
    'total_departments': total_depts,
    'total_institutes': total_insts,
    'zero_citation_publications': zero_cit_pubs,
    'zero_citation_percentage': round(zero_cit_pubs / total_records * 100, 2),
    'highly_cited_100': highly_cited_100,
    'highly_cited_500': highly_cited_500,
    'international_collaborations': intl_collab_pubs,
    'international_collab_percentage': round(intl_collab_pubs / total_records * 100, 2),
    'interdepartmental_collaborations': interdept_collab_pubs,
    'interdepartmental_collab_percentage': round(interdept_collab_pubs / total_records * 100, 2),
    'open_access_publications': oa_pubs,
    'open_access_percentage': round(oa_pubs / total_records * 100, 2),
    'min_year': min_year,
    'max_year': max_year,
    'avg_pubs_per_year': avg_pubs_per_year
}

print(f"  Total Records: {total_records:,} (Unique: {unique_pubs:,})")
print(f"  Total Citations: {total_citations:,} | Institutional h-index: {inst_h_index}")
print(f"  Departments: {total_depts} | Institutes: {total_insts} | Researchers: {total_researchers:,}")

# 2. ANNUAL PRODUCTIVITY TRENDS (1903 - 2027)
print("\nComputing Annual Research Productivity...")
annual_df = pd.read_sql_query("""
    SELECT Publication_Year as year,
           COUNT(*) as total_pubs,
           SUM(CASE WHEN Duplicate_Status IN ('Unique', 'Duplicate_Primary') THEN 1 ELSE 0 END) as unique_pubs,
           SUM(Cited_By_Num) as total_cits,
           AVG(Cited_By_Num) as avg_cits,
           SUM(Is_International) as intl_collab,
           SUM(Is_Interdepartmental) as interdept_collab,
           SUM(CASE WHEN [Document Type] = 'Article' THEN 1 ELSE 0 END) as pubs_article,
           SUM(CASE WHEN [Document Type] = 'Review' THEN 1 ELSE 0 END) as pubs_review,
           SUM(CASE WHEN [Document Type] = 'Book chapter' THEN 1 ELSE 0 END) as pubs_book_chapter,
           SUM(CASE WHEN [Document Type] = 'Conference paper' THEN 1 ELSE 0 END) as pubs_conf_paper,
           SUM(CASE WHEN [Document Type] NOT IN ('Article', 'Review', 'Book chapter', 'Conference paper') THEN 1 ELSE 0 END) as pubs_other,
           SUM(CASE WHEN [Document Type] = 'Article' THEN Cited_By_Num ELSE 0 END) as cits_article,
           SUM(CASE WHEN [Document Type] = 'Review' THEN Cited_By_Num ELSE 0 END) as cits_review,
           SUM(CASE WHEN [Document Type] = 'Book chapter' THEN Cited_By_Num ELSE 0 END) as cits_book_chapter,
           SUM(CASE WHEN [Document Type] = 'Conference paper' THEN Cited_By_Num ELSE 0 END) as cits_conf_paper,
           SUM(CASE WHEN [Document Type] NOT IN ('Article', 'Review', 'Book chapter', 'Conference paper') THEN Cited_By_Num ELSE 0 END) as cits_other
    FROM master_publications
    WHERE Publication_Year IS NOT NULL
    GROUP BY Publication_Year
    ORDER BY Publication_Year ASC
""", conn)
annual_trends = annual_df.to_dict(orient='records')

# 3. THREE-PERIOD LONGITUDINAL COMPARISON
print("\nComputing Three-Period Comparative Analysis...")
period_df = pd.read_sql_query("""
    SELECT Dataset_Period as period,
           COUNT(*) as total_pubs,
           SUM(CASE WHEN Duplicate_Status IN ('Unique', 'Duplicate_Primary') THEN 1 ELSE 0 END) as unique_pubs,
           SUM(Cited_By_Num) as total_cits,
           ROUND(AVG(Cited_By_Num), 2) as avg_cits,
           SUM(CASE WHEN Cited_By_Num >= 100 THEN 1 ELSE 0 END) as highly_cited_100,
           SUM(CASE WHEN Cited_By_Num = 0 THEN 1 ELSE 0 END) as zero_cits,
           SUM(Is_International) as intl_collab,
           SUM(Is_Interdepartmental) as interdept_collab,
           SUM(CASE WHEN [Open Access] IS NOT NULL AND [Open Access] != '' AND [Open Access] != 'nan' THEN 1 ELSE 0 END) as open_access
    FROM master_publications
    GROUP BY Dataset_Period
    ORDER BY MIN(Publication_Year) ASC
""", conn)

three_periods = []
for _, r in period_df.iterrows():
    p = r['period']
    t_pubs = r['total_pubs']
    three_periods.append({
        'period': p,
        'total_publications': int(t_pubs),
        'unique_publications': int(r['unique_pubs']),
        'total_citations': int(r['total_cits']),
        'avg_citations': float(r['avg_cits']),
        'highly_cited_100': int(r['highly_cited_100']),
        'zero_citations': int(r['zero_cits']),
        'zero_citation_pct': round(r['zero_cits'] / t_pubs * 100, 2),
        'international_collab': int(r['intl_collab']),
        'international_collab_pct': round(r['intl_collab'] / t_pubs * 100, 2),
        'interdepartmental_collab': int(r['interdept_collab']),
        'interdepartmental_collab_pct': round(r['interdept_collab'] / t_pubs * 100, 2),
        'open_access': int(r['open_access']),
        'open_access_pct': round(r['open_access'] / t_pubs * 100, 2)
    })

# 4. DEPARTMENT-WISE SCIENTOMETRIC PERFORMANCE
print("\nComputing Department-Wise Scientometric Performance...")
dept_perf_df = pd.read_sql_query("""
    SELECT pd.Department,
           pd.Institute,
           COUNT(DISTINCT pd.Original_Record_ID) as publication_participations,
           ROUND(SUM(pd.Fractional_Weight), 2) as fractional_publications,
           SUM(mp.Cited_By_Num) as total_citations,
           ROUND(AVG(mp.Cited_By_Num), 2) as avg_citations,
           SUM(CASE WHEN mp.Cited_By_Num >= 100 THEN 1 ELSE 0 END) as highly_cited_100,
           SUM(CASE WHEN mp.Cited_By_Num = 0 THEN 1 ELSE 0 END) as zero_citations,
           SUM(mp.Is_Interdepartmental) as interdepartmental_pubs,
           SUM(mp.Is_International) as international_pubs
    FROM publication_departments pd
    JOIN master_publications mp ON pd.Original_Record_ID = mp.Original_Record_ID
    WHERE pd.Department != 'Banaras Hindu University (Central / General)'
    GROUP BY pd.Department, pd.Institute
    ORDER BY publication_participations DESC
""", conn)

# Compute department h-indices
dept_h_indices = {}
dept_cits_data = pd.read_sql_query("""
    SELECT pd.Department, mp.Cited_By_Num
    FROM publication_departments pd
    JOIN master_publications mp ON pd.Original_Record_ID = mp.Original_Record_ID
    WHERE pd.Department != 'Banaras Hindu University (Central / General)'
    ORDER BY pd.Department, mp.Cited_By_Num DESC
""", conn)

for dept, group in dept_cits_data.groupby('Department'):
    cits = group['Cited_By_Num'].tolist()
    h = 0
    for idx, c in enumerate(cits):
        if c >= idx + 1:
            h = idx + 1
        else:
            break
    dept_h_indices[dept] = h

dept_perf_df['h_index'] = dept_perf_df['Department'].map(dept_h_indices).fillna(0).astype(int)
dept_perf_df['percentage_of_bhu_pubs'] = round(dept_perf_df['publication_participations'] / total_records * 100, 2)
dept_perf_df['percentage_of_bhu_cits'] = round(dept_perf_df['total_citations'] / total_citations * 100, 2)

department_rankings = dept_perf_df.to_dict(orient='records')

# 5. INSTITUTE-WISE PERFORMANCE
print("\nComputing Institute-Wise Performance...")
inst_perf_df = pd.read_sql_query("""
    SELECT pi.Institute,
           COUNT(DISTINCT pi.Original_Record_ID) as publication_participations,
           ROUND(SUM(pi.Fractional_Weight), 2) as fractional_publications,
           SUM(mp.Cited_By_Num) as total_citations,
           ROUND(AVG(mp.Cited_By_Num), 2) as avg_citations,
           COUNT(DISTINCT pd.Department) as contributing_departments,
           SUM(CASE WHEN mp.Cited_By_Num >= 100 THEN 1 ELSE 0 END) as highly_cited_100,
           SUM(mp.Is_International) as international_pubs,
           SUM(mp.Is_Interdepartmental) as interdepartmental_pubs
    FROM publication_institutes pi
    JOIN master_publications mp ON pi.Original_Record_ID = mp.Original_Record_ID
    LEFT JOIN publication_departments pd ON pi.Original_Record_ID = pd.Original_Record_ID
    WHERE pi.Institute != 'University Central'
    GROUP BY pi.Institute
    ORDER BY publication_participations DESC
""", conn)

inst_h_indices = {}
inst_cits_data = pd.read_sql_query("""
    SELECT pi.Institute, mp.Cited_By_Num
    FROM publication_institutes pi
    JOIN master_publications mp ON pi.Original_Record_ID = mp.Original_Record_ID
    WHERE pi.Institute != 'University Central'
    ORDER BY pi.Institute, mp.Cited_By_Num DESC
""", conn)

for inst, group in inst_cits_data.groupby('Institute'):
    cits = group['Cited_By_Num'].tolist()
    h = 0
    for idx, c in enumerate(cits):
        if c >= idx + 1:
            h = idx + 1
        else:
            break
    inst_h_indices[inst] = h

inst_perf_df['h_index'] = inst_perf_df['Institute'].map(inst_h_indices).fillna(0).astype(int)
inst_perf_df['percentage_of_bhu_pubs'] = round(inst_perf_df['publication_participations'] / total_records * 100, 2)
inst_perf_df['percentage_of_bhu_cits'] = round(inst_perf_df['total_citations'] / total_citations * 100, 2)

institute_rankings = inst_perf_df.to_dict(orient='records')

# 6. DOCUMENT TYPE ANALYSIS
print("\nComputing Document Type Distribution...")
doc_df = pd.read_sql_query("""
    SELECT [Document Type] as doc_type,
           COUNT(*) as total_pubs,
           SUM(Cited_By_Num) as total_cits,
           ROUND(AVG(Cited_By_Num), 2) as avg_cits
    FROM master_publications
    GROUP BY [Document Type]
    ORDER BY total_pubs DESC
""", conn)
doc_df['percentage'] = round(doc_df['total_pubs'] / total_records * 100, 2)
doc_types = doc_df.to_dict(orient='records')

# 7. CITATION DISTRIBUTION TIERS
print("\nComputing Citation Distribution Tiers...")
tier_df = pd.read_sql_query("""
    SELECT 
        CASE 
            WHEN Cited_By_Num = 0 THEN '0 Citations'
            WHEN Cited_By_Num BETWEEN 1 AND 9 THEN '1 - 9 Citations'
            WHEN Cited_By_Num BETWEEN 10 AND 49 THEN '10 - 49 Citations'
            WHEN Cited_By_Num BETWEEN 50 AND 99 THEN '50 - 99 Citations'
            WHEN Cited_By_Num BETWEEN 100 AND 499 THEN '100 - 499 Citations'
            ELSE '500+ Citations (Super Highly Cited)'
        END as tier,
        COUNT(*) as pub_count,
        SUM(Cited_By_Num) as total_cits
    FROM master_publications
    GROUP BY tier
    ORDER BY MIN(Cited_By_Num) ASC
""", conn)
citation_tiers = tier_df.to_dict(orient='records')

# 8. TOP 50 HIGHLY CITED PUBLICATIONS
print("\nExtracting Top 50 Highly Cited Publications...")
top_pubs_df = pd.read_sql_query("""
    SELECT Original_Record_ID, Title, Authors, [Source title] as Journal, Publication_Year as Year,
           Cited_By_Num as Citations, Clean_DOI as DOI, Mapped_Departments as Departments,
           Mapped_Institutes as Institutes, [Document Type] as Document_Type
    FROM master_publications
    ORDER BY Cited_By_Num DESC
    LIMIT 50
""", conn)
top_publications = top_pubs_df.to_dict(orient='records')

# Save comprehensive precomputed aggregates to JSON
dashboard_data = {
    'kpis': kpis,
    'annual_trends': annual_trends,
    'three_periods': three_periods,
    'department_rankings': department_rankings,
    'institute_rankings': institute_rankings,
    'document_types': doc_types,
    'citation_tiers': citation_tiers,
    'top_publications': top_publications
}

out_agg_json = os.path.join('data', 'processed', 'dashboard_aggregates.json')
with open(out_agg_json, 'w', encoding='utf-8') as f:
    json.dump(dashboard_data, f, indent=2)
print(f"\nSaved dashboard aggregates to {out_agg_json}")

conn.close()
print("Phase 8: Precomputing Analytical Aggregates Completed Successfully!")
