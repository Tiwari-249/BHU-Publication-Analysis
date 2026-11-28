import json

with open('data/processed/dashboard_aggregates.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

depts = data.get('department_rankings', [])
print("Total departments in department_rankings:", len(depts))
if depts:
    print("Top 5 departments:")
    for d in depts[:5]:
        print(" ", d)
