import re

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    js = f.read()

# Extract all IDs from index.html
html_ids = set(re.findall(r'id=["\']([a-zA-Z0-9_\-]+)["\']', html))
print(f"Total IDs in index.html: {len(html_ids)}")

# Extract all getElementById calls in js
js_get_ids = re.findall(r'document\.getElementById\(["\']([a-zA-Z0-9_\-]+)["\']\)', js)
print(f"Total getElementById calls in dashboard.js: {len(js_get_ids)}")

missing_ids = []
for gid in set(js_get_ids):
    if gid not in html_ids:
        missing_ids.append(gid)

print(f"\nMissing IDs ({len(missing_ids)}):")
for m in sorted(missing_ids):
    print(" -", m)

# Also check querySelector calls
qs_ids = re.findall(r'querySelector(?:All)?\(["\']#([a-zA-Z0-9_\-]+)', js)
print(f"\nTotal querySelector(#...) calls: {len(qs_ids)}")
missing_qs = []
for qid in set(qs_ids):
    if qid not in html_ids:
        missing_qs.append(qid)

print(f"\nMissing querySelector IDs ({len(missing_qs)}):")
for m in sorted(missing_qs):
    print(" -", m)
