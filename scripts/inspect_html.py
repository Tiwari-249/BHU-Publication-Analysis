import re

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines, 1):
    if 'id="pane-' in line or 'class="tab-pane' in line:
        print(f"{i}: {line.strip()}")
