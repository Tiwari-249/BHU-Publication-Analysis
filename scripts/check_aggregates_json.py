import json

with open('data/processed/dashboard_aggregates.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print("Keys in dashboard_aggregates.json:", list(data.keys()))
print("\nKPIs:", data.get('kpis'))
print("\nInstitute rankings count:", len(data.get('institute_rankings', [])))
for inst in data.get('institute_rankings', [])[:10]:
    print(" ", inst)

print("\nDepartment rankings count:", len(data.get('departments', [])))
for dept in data.get('departments', [])[:5]:
    print(" ", dept)
