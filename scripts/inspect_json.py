import json

with open('data/processed/subject_analytics.json', 'r', encoding='utf-8') as f:
    subj = json.load(f)

print("Subject JSON keys:", list(subj.keys()))
print("subj['summary'] type:", type(subj['summary']))
if isinstance(subj['summary'], dict):
    print("subj['summary'] keys:", list(subj['summary'].keys()))
    print("subj['summary'] sample:", subj['summary'])
print("subj['subjects'] count:", len(subj.get('subjects', [])))
if subj.get('subjects'):
    print("First subject:", subj['subjects'][0])

with open('data/processed/domain_analytics.json', 'r', encoding='utf-8') as f:
    dom = json.load(f)

print("\nDomain JSON keys:", list(dom.keys()))
print("dom['domains'] count:", len(dom.get('domains', [])))
if dom.get('domains'):
    print("First domain:", dom['domains'][0])
print("dom['emerging_themes'] count:", len(dom.get('emerging_themes', [])))
if dom.get('emerging_themes'):
    print("First emerging theme:", dom['emerging_themes'][0])
