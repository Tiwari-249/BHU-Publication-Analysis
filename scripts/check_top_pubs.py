import json
with open('data/processed/dashboard_aggregates.json', 'r', encoding='utf-8') as f:
    d = json.load(f)
print("Top pub authors:", d['top_publications'][0]['Authors'])
