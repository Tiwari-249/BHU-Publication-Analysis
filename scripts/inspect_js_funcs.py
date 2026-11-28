import re

with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

functions = []
for i, line in enumerate(lines, 1):
    m = re.match(r'^(async\s+)?function\s+([a-zA-Z0-9_]+)', line.strip())
    if m:
        functions.append((i, m.group(0)))

print(f"Total functions in dashboard.js: {len(functions)}")
for f in functions:
    print(f"Line {f[0]}: {f[1]}")
