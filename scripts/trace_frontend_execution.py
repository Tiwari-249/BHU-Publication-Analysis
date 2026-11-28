import re

with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    js = f.read()

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Check onclick handlers in HTML
onclicks = re.findall(r'onclick=["\']([a-zA-Z0-9_]+)\(', html)
print(f"Total onclick handlers in HTML: {len(onclicks)}")
for handler in sorted(set(onclicks)):
    # Check if handler is defined in JS
    if not re.search(rf'function\s+{handler}\b', js):
        print(f"CRITICAL: onclick handler '{handler}' is NOT DEFINED in dashboard.js!")

# Check onchange handlers in HTML
onchanges = re.findall(r'onchange=["\']([a-zA-Z0-9_]+)\(', html)
print(f"\nTotal onchange handlers in HTML: {len(onchanges)}")
for handler in sorted(set(onchanges)):
    if not re.search(rf'function\s+{handler}\b', js):
        print(f"CRITICAL: onchange handler '{handler}' is NOT DEFINED in dashboard.js!")

# Check oninput handlers in HTML
oninputs = re.findall(r'oninput=["\']([a-zA-Z0-9_]+)\(', html)
print(f"\nTotal oninput handlers in HTML: {len(oninputs)}")
for handler in sorted(set(oninputs)):
    if not re.search(rf'function\s+{handler}\b', js):
        print(f"CRITICAL: oninput handler '{handler}' is NOT DEFINED in dashboard.js!")
