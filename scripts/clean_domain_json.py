import json

with open('data/processed/domain_analytics.json', 'r', encoding='utf-8') as f:
    dom = json.load(f)

# Filter out None from emerging and declining themes
dom['emerging_themes'] = [t for t in dom['emerging_themes'] if t['theme'] and t['theme'].lower() not in ('none', 'priority journal', 'article', 'india', 'human', 'humans')]
dom['declining_themes'] = [t for t in dom['declining_themes'] if t['theme'] and t['theme'].lower() not in ('none', 'priority journal', 'article', 'india', 'human', 'humans')]

for d in dom['domains']:
    d['top_keywords'] = [k for k in d['top_keywords'] if k['keyword'] and k['keyword'].lower() not in ('none', 'priority journal', 'article', 'india', 'human', 'humans')][:25]

with open('data/processed/domain_analytics.json', 'w', encoding='utf-8') as f:
    json.dump(dom, f, indent=2)

print("Cleaned domain_analytics.json successfully.")
for t in dom['emerging_themes'][:10]:
    print(f"  {t['theme']}: +{t['growth_pct']}% (P2: {t['frequency_p2']} -> P3: {t['frequency_p3']})")
