import re
import json

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Match all sections with id="pane-..."
section_matches = list(re.finditer(r'(<section[^>]+id=["\'](pane-[a-zA-Z0-9_\-]+)["\'][^>]*>)', html))
print(f"Total sections matched: {len(section_matches)}")

inventory = []

for i, m in enumerate(section_matches):
    start = m.start()
    end = section_matches[i+1].start() if i+1 < len(section_matches) else html.find('<!-- MODALS', start)
    if end == -1 or end < start:
        end = html.find('</main>', start)
    if end == -1 or end < start:
        end = len(html)
        
    pane_content = html[start:end]
    pane_id = m.group(2)
    pane_tag = m.group(1)
    
    # Headings
    h_tags = re.findall(r'<h[1-4][^>]*>(.*?)</h[1-4]>', pane_content)
    clean_h = [re.sub(r'<[^>]+>', '', h).strip() for h in h_tags]
    
    # Canvases
    canvases = re.findall(r'<canvas[^>]+id=["\']([^"\']+)["\']', pane_content)
    
    # Tables
    tables = re.findall(r'<table[^>]+id=["\']([^"\']+)["\']', pane_content)
    
    # Form controls
    inputs = re.findall(r'<(?:select|input)[^>]+id=["\']([^"\']+)["\']', pane_content)
    buttons = re.findall(r'<button[^>]+id=["\']([^"\']+)["\']', pane_content)
    
    # KPI / Metric cards
    kpi_cards = re.findall(r'<div[^>]+class=["\'][^"\']*(?:kpi-card|stat-card|metric-card|card)[^"\']*["\'][^>]*>(.*?)</div>', pane_content, re.DOTALL)
    card_labels = re.findall(r'class=["\'](?:kpi-label|stat-label|card-title)[^"\']*["\'][^>]*>(.*?)</div>', pane_content)
    
    # Chart titles
    chart_titles = re.findall(r'class=["\']chart-title["\'][^>]*>(.*?)</div>', pane_content)

    # Any interactive badges or spans with id
    dynamic_spans = re.findall(r'<(?:span|div|strong|p)[^>]+id=["\']([^"\']+)["\']', pane_content)
    
    pane_info = {
        'index': i + 1,
        'id': pane_id,
        'headings': clean_h,
        'chart_titles': [re.sub(r'<[^>]+>', '', ct).strip() for ct in chart_titles],
        'canvases': canvases,
        'tables': tables,
        'inputs': inputs,
        'buttons': buttons,
        'dynamic_ids': dynamic_spans,
        'kpi_count': len(kpi_cards),
        'kpi_labels': [re.sub(r'<[^>]+>', '', cl).strip() for cl in card_labels]
    }
    inventory.append(pane_info)

# Also modals inventory
modals_section = html[html.find('<!-- MODALS'):]
modal_divs = re.findall(r'<div[^>]+id=["\'](modal-[a-zA-Z0-9_\-]+)["\'][^>]*class=["\']([^"\']+)["\']', modals_section)
print(f"Modals count: {len(modal_divs)}")

output_data = {
    'total_panes': len(inventory),
    'panes': inventory,
    'modals': [{'id': mid, 'class': mcls} for mid, mcls in modal_divs]
}

with open('inventory_raw.json', 'w', encoding='utf-8') as f:
    json.dump(output_data, f, indent=2)

print("\nSaved inventory_raw.json successfully!")
for p in inventory:
    print(f"[{p['index']:02d}] {p['id']}: {len(p['canvases'])} charts | {len(p['tables'])} tables | {len(p['inputs'])} inputs | {len(p['buttons'])} buttons | {len(p['kpi_labels'])} KPIs")
