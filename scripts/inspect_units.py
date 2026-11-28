import sqlite3

conn = sqlite3.connect('data/processed/bhu_analytics.db')
c = conn.cursor()

print("--- Distinct Institutes in publication_institutes ---")
insts = c.execute("SELECT DISTINCT Institute, COUNT(*) FROM publication_institutes GROUP BY Institute ORDER BY COUNT(*) DESC;").fetchall()
for i, count in insts:
    print(f"  {i}: {count}")

print("\n--- Distinct Departments and their Institutes in publication_departments ---")
depts = c.execute("SELECT Department, Institute, COUNT(*) FROM publication_departments GROUP BY Department, Institute ORDER BY COUNT(*) DESC LIMIT 15;").fetchall()
for d, i, count in depts:
    print(f"  {d} ({i}): {count}")

conn.close()
