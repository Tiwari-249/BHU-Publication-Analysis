import re

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

sidebar_panes = re.findall(r'data-pane=["\']([^"\']+)["\']', html)
print("Sidebar panes:", sidebar_panes)

sections = re.findall(r'<section\s+id=["\']([^"\']+)["\']', html)
print("\nSection IDs in HTML:", sections)

for p in sidebar_panes:
    if p not in sections:
        print(f"ERROR: Sidebar pane '{p}' HAS NO MATCHING <section id='{p}'> in HTML!")
    else:
        print(f"OK: Sidebar pane '{p}' matches <section id='{p}'>")
