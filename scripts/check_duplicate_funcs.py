import re

with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    text = f.read()

funcs = re.findall(r'^(?:async\s+)?function\s+([a-zA-Z0-9_]+)', text, re.MULTILINE)
from collections import Counter
counts = Counter(funcs)
print("Function definition counts:")
for name, c in counts.items():
    if c > 1:
        print(f"DUPLICATE: {name} defined {c} times!")
