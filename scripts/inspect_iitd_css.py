import re

def inspect_css(filename, title):
    print(f"\n==================== {title} ({filename}) ====================")
    with open(filename, 'r', encoding='utf-8', errors='ignore') as f:
        text = f.read()
    
    # Root variables
    vars_found = re.findall(r'(--[a-zA-Z0-9_\-]+)\s*:\s*([^;]+);', text)
    if vars_found:
        print("Root / CSS Variables:")
        for v, val in vars_found[:25]:
            print(f"  {v}: {val.strip()}")

    # Selectors for card, stat, chart, table, header, nav
    classes = re.findall(r'\.([a-zA-Z0-9_\-]+)\s*\{', text)
    print(f"Total CSS Classes: {len(classes)}")
    key_classes = [c for c in classes if any(k in c.lower() for k in ['stat', 'card', 'header', 'nav', 'table', 'filter', 'kpi', 'badge', 'hero', 'btn'])]
    print("Key Classes Sample:", list(set(key_classes))[:35])

inspect_css('scratch_research.css', 'RESEARCH DASHBOARD CSS')
inspect_css('scratch_main-nav-bar.css', 'MAIN NAV BAR CSS')
inspect_css('scratch_top-utility-bar.css', 'TOP UTILITY BAR CSS')
