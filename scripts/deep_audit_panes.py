import re

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Let's find each pane's opening tag and header
pane_matches = list(re.finditer(r'(<div[^>]+id=["\'](pane-[a-zA-Z0-9_\-]+)["\'][^>]*>)', html))
print(f"Total panes matched: {len(pane_matches)}")

for i, m in enumerate(pane_matches):
    start = m.start()
    end = pane_matches[i+1].start() if i+1 < len(pane_matches) else len(html)
    pane_content = html[start:end]
    pane_id = m.group(2)
    pane_tag = m.group(1)
    
    # Extract titles/headings inside pane
    h_tags = re.findall(r'<h[1-4][^>]*>(.*?)</h[1-4]>', pane_content)
    clean_h = [re.sub(r'<[^>]+>', '', h).strip() for h in h_tags]
    
    # Extract cards
    cards = re.findall(r'class=["\']([^"\']*(?:card|kpi|stat)[^"\']*)["\']', pane_content)
    
    # Extract charts
    canvases = re.findall(r'<canvas[^>]+id=["\']([^"\']+)["\']', pane_content)
    
    # Extract tables
    tables = re.findall(r'<table[^>]+id=["\']([^"\']+)["\']', pane_content)
    
    # Extract inputs/filters/buttons
    controls = re.findall(r'<(?:select|input|button)[^>]+id=["\']([^"\']+)["\']', pane_content)
    
    print(f"\n==========================================")
    print(f"PANE #{i+1}: {pane_id}")
    print(f"Tag: {pane_tag}")
    print(f"Headings: {clean_h[:4]}")
    print(f"Canvases/Charts ({len(canvases)}): {canvases}")
    print(f"Tables ({len(tables)}): {tables}")
    print(f"Form Controls/Buttons ({len(controls)}): {controls}")
    print(f"Card classes sample: {set(cards)}")
