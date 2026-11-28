import sqlite3
import pandas as pd

conn = sqlite3.connect('data/processed/bhu_analytics.db')

# 1. Test Document Type breakdown by year
query_doc = """
SELECT Publication_Year as year,
       COUNT(*) as total_pubs,
       SUM(CASE WHEN [Document Type] = 'Article' THEN 1 ELSE 0 END) as pubs_article,
       SUM(CASE WHEN [Document Type] = 'Review' THEN 1 ELSE 0 END) as pubs_review,
       SUM(CASE WHEN [Document Type] = 'Book chapter' THEN 1 ELSE 0 END) as pubs_book_chapter,
       SUM(CASE WHEN [Document Type] = 'Conference paper' THEN 1 ELSE 0 END) as pubs_conf_paper,
       SUM(CASE WHEN [Document Type] NOT IN ('Article', 'Review', 'Book chapter', 'Conference paper') THEN 1 ELSE 0 END) as pubs_other,
       SUM(Cited_By_Num) as total_cits,
       SUM(CASE WHEN [Document Type] = 'Article' THEN Cited_By_Num ELSE 0 END) as cits_article,
       SUM(CASE WHEN [Document Type] = 'Review' THEN Cited_By_Num ELSE 0 END) as cits_review,
       SUM(CASE WHEN [Document Type] = 'Book chapter' THEN Cited_By_Num ELSE 0 END) as cits_book_chapter,
       SUM(CASE WHEN [Document Type] = 'Conference paper' THEN Cited_By_Num ELSE 0 END) as cits_conf_paper,
       SUM(CASE WHEN [Document Type] NOT IN ('Article', 'Review', 'Book chapter', 'Conference paper') THEN Cited_By_Num ELSE 0 END) as cits_other
FROM master_publications
WHERE Publication_Year IS NOT NULL
GROUP BY Publication_Year
ORDER BY Publication_Year ASC;
"""

df_doc = pd.read_sql_query(query_doc, conn)

print("Document Type Stacking Check:")
print("Total Pubs check:", (df_doc['total_pubs'] == (df_doc['pubs_article'] + df_doc['pubs_review'] + df_doc['pubs_book_chapter'] + df_doc['pubs_conf_paper'] + df_doc['pubs_other'])).all())
print("Total Cits check:", (df_doc['total_cits'] == (df_doc['cits_article'] + df_doc['cits_review'] + df_doc['cits_book_chapter'] + df_doc['cits_conf_paper'] + df_doc['cits_other'])).all())
print("Total Pubs across all years:", df_doc['total_pubs'].sum())
print("Total Cits across all years:", df_doc['total_cits'].sum())

# 2. Test Collaboration Mode breakdown by year
query_collab = """
SELECT Publication_Year as year,
       COUNT(*) as total_pubs,
       SUM(CASE WHEN Is_International = 1 THEN 1 ELSE 0 END) as pubs_intl,
       SUM(CASE WHEN Is_International = 0 AND (Is_Interdepartmental = 1 OR Clean_Author_Full_Names LIKE '%Indian%' OR Affiliations LIKE '%India%') THEN 1 ELSE 0 END) as pubs_national,
       SUM(Cited_By_Num) as total_cits
FROM master_publications
WHERE Publication_Year IS NOT NULL
GROUP BY Publication_Year
ORDER BY Publication_Year ASC;
"""

# 3. Test Citation Tier breakdown for citations by year
query_cit_tiers = """
SELECT Publication_Year as year,
       SUM(Cited_By_Num) as total_cits,
       SUM(CASE WHEN Cited_By_Num >= 100 THEN Cited_By_Num ELSE 0 END) as cits_tier_100_plus,
       SUM(CASE WHEN Cited_By_Num >= 50 AND Cited_By_Num < 100 THEN Cited_By_Num ELSE 0 END) as cits_tier_50_99,
       SUM(CASE WHEN Cited_By_Num >= 10 AND Cited_By_Num < 50 THEN Cited_By_Num ELSE 0 END) as cits_tier_10_49,
       SUM(CASE WHEN Cited_By_Num >= 1 AND Cited_By_Num < 10 THEN Cited_By_Num ELSE 0 END) as cits_tier_1_9
FROM master_publications
WHERE Publication_Year IS NOT NULL
GROUP BY Publication_Year
ORDER BY Publication_Year ASC;
"""
df_cits = pd.read_sql_query(query_cit_tiers, conn)
print("\nCitation Tiers Stacking Check:")
tier_sum = df_cits['cits_tier_100_plus'] + df_cits['cits_tier_50_99'] + df_cits['cits_tier_10_49'] + df_cits['cits_tier_1_9']
print("Total Cits == Tier sum:", (df_cits['total_cits'] == tier_sum).all())
print("Total Cits across all years in tiers:", tier_sum.sum())

conn.close()
