import re

content = open('app/static/js/dashboard.js', encoding='utf-8').read()
html = open('app/templates/index.html', encoding='utf-8').read()

# Find all document.getElementById('XYZ')...
matches = re.finditer(r'document\.getElementById\([\'"]([^\'"]+)[\'"]\)\.([a-zA-Z0-9_]+)', content)
for m in matches:
    id_name = m.group(1)
    prop = m.group(2)
    if id_name not in html:
        print(f'CRITICAL: document.getElementById("{id_name}").{prop} - ID NOT in HTML!')

# Find all document.querySelector('#XYZ')...
matches_qs = re.finditer(r'document\.querySelector\([\'"]#([a-zA-Z0-9_\-]+)[^\'"]*[\'"]\)\.([a-zA-Z0-9_]+)', content)
for m in matches_qs:
    id_name = m.group(1)
    prop = m.group(2)
    if id_name not in html:
        print(f'CRITICAL: document.querySelector("#{id_name}").{prop} - ID NOT in HTML!')
