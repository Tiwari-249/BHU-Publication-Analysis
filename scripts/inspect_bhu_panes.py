import re

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Find top bar
topbar_match = re.search(r'<!-- TOP BAR -->.*?(?=<!-- PANE:|<main|<div class="content)', html, re.DOTALL | re.IGNORECASE)
if topbar_match:
    print("=== TOP BAR ===")
    print(topbar_match.group(0)[:1500])

# Find all pane comments and divs
panes = re.findall(r'<div[^>]+id=["\'](pane-[^"\']+)["\'][^>]*class=["\']([^"\']+)["\']', html)
print("\n=== PANES WITH CLASSES ===")
for pid, pcls in panes:
    print(f"  ID: {pid} | Class: {pcls}")

# Look at script tags at bottom of index.html
scripts = re.findall(r'<script[^>]*src=["\']([^"\']+)["\']', html)
print("\n=== SCRIPTS AT BOTTOM ===")
for s in scripts:
    print("  Script:", s)

# Look for inline scripts
inline_scripts = re.findall(r'<script(?![^>]*src)[^>]*>(.*?)</script>', html, re.DOTALL)
print(f"\n=== INLINE SCRIPTS ({len(inline_scripts)}) ===")
for i, iscr in enumerate(inline_scripts):
    print(f"Script {i} preview:", iscr.strip()[:300])
