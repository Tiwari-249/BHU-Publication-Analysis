import re
import os

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

print("HTML Length:", len(html))

# Let's inspect the top 150 lines and navigation
lines = html.splitlines()
print("\n--- First 60 lines of index.html ---")
print("\n".join(lines[:60]))

# Search for sidebar or nav items
sidebar_match = re.search(r'<aside[^>]*>.*?</aside>', html, re.DOTALL | re.IGNORECASE)
if not sidebar_match:
    sidebar_match = re.search(r'<div[^>]*class=["\'][^"\']*(?:sidebar|nav-container|navigation)[^"\']*["\'][^>]*>.*?</(?:div|aside)>', html, re.DOTALL | re.IGNORECASE)

print("\n--- Navigation / Sidebar HTML snippet ---")
# Let's find nav elements
nav_elements = re.findall(r'<nav[^>]*>.*?</nav>', html, re.DOTALL | re.IGNORECASE)
for i, ne in enumerate(nav_elements):
    print(f"\nNav {i} (Length {len(ne)}):")
    print(ne[:1000])

# Find all buttons or links with data-pane, data-tab, onclick, or href="#pane"
pane_triggers = re.findall(r'<(?:a|button|li)[^>]+(?:data-pane|data-tab|href|onclick)=["\'][^"\']*pane-[^"\']*["\'][^>]*>.*?</(?:a|button|li)>', html, re.DOTALL | re.IGNORECASE)
print(f"\nPane triggers found ({len(pane_triggers)}):")
for pt in pane_triggers[:20]:
    clean = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', pt)).strip()
    print("  ->", clean, "| Raw:", pt[:120])

# Check all pane divs
pane_divs = re.findall(r'<div[^>]+id=["\'](pane-[a-zA-Z0-9_\-]+)["\'][^>]*>', html)
print(f"\nAll 15 Panes identified in DOM ({len(pane_divs)}):")
for p in pane_divs:
    print("  -", p)
