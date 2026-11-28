import re

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    text = f.read()

for m in re.finditer(r'id=["\']modal-[^"\']+["\']', text):
    print(m.group())
