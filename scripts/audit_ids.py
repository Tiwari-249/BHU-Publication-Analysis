import re
import json

with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    js_text = f.read()

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    html_text = f.read()

# Find all getElementById in JS
get_el_ids = set(re.findall(r'document\.getElementById\(["\']([a-zA-Z0-9_\-]+)["\']\)', js_text))
query_ids = set(re.findall(r'querySelector(?:All)?\(["\']#([a-zA-Z0-9_\-]+)["\']\)', js_text))

all_js_ids = get_el_ids.union(query_ids)
print(f"Total distinct IDs referenced in JS: {len(all_js_ids)}")

# Check which exist in HTML
html_ids = set(re.findall(r'id=["\']([a-zA-Z0-9_\-]+)["\']', html_text))
print(f"Total distinct IDs found in HTML: {len(html_ids)}")

missing_in_html = all_js_ids - html_ids
print(f"IDs in JS but missing in HTML: {missing_in_html}")

used_in_html = html_ids.intersection(all_js_ids)
print(f"IDs used by both JS and HTML: {len(used_in_html)}")

output_data = {
    'all_js_ids': sorted(list(all_js_ids)),
    'html_ids': sorted(list(html_ids)),
    'missing_in_html': sorted(list(missing_in_html)),
}

with open('js_html_id_audit.json', 'w', encoding='utf-8') as f:
    json.dump(output_data, f, indent=2)

print("Saved js_html_id_audit.json")
