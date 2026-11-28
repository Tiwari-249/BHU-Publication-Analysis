import re
import json

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

print("Searching for modals...")
# Find elements with class containing modal
modal_matches = re.finditer(r'<div[^>]+id=["\']([^"\']+)["\'][^>]*class=["\']([^"\']*modal[^"\']*)["\']', html, re.IGNORECASE)
found_modals = []
for m in modal_matches:
    mid = m.group(1)
    mcls = m.group(2)
    start = m.start()
    end = html.find('</div>\n  </div>', start)
    content = html[start:start+1000]
    print(f"Modal ID: {mid} | Class: {mcls}")
    title = re.search(r'<h[1-4][^>]*>(.*?)</h[1-4]>', content)
    tables = re.findall(r'<table[^>]+id=["\']([^"\']+)["\']', content)
    close_btn = re.findall(r'class=["\'][^"\']*(?:close|modal-close)[^"\']*["\']', content)
    found_modals.append({
        'id': mid,
        'class': mcls,
        'title': title.group(1) if title else '',
        'tables': tables,
        'close_btn': close_btn
    })

print("\n--- Modals Summary ---")
for fm in found_modals:
    print(fm)

# Check all export buttons or links
exports = re.findall(r'<(?:a|button)[^>]+(?:href|id|onclick)=["\'][^"\']*(?:export|download|report|docx|xlsx|csv)[^"\']*["\'][^>]*>.*?</(?:a|button)>', html, re.DOTALL | re.IGNORECASE)
print(f"\n--- Export / Download triggers ({len(exports)}) ---")
for ex in exports:
    clean = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', ex)).strip()
    print("  ->", clean, "| Tag:", ex[:140])
