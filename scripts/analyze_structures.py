import re
import os
import json

def analyze_iitd_details():
    with open('scratch_iitd.html', 'r', encoding='utf-8', errors='ignore') as f:
        html = f.read()

    print("=== IIT DELHI MAIN CONTENT & STYLING ===")
    
    # Check for body background, main container
    body_tag = re.search(r'<body[^>]*>', html)
    print("Body tag:", body_tag.group(0) if body_tag else "N/A")

    # Find the research specific navigation / sub-nav
    research_nav = re.search(r'<div[^>]*class=["\'][^"\']*research-nav[^"\']*["\'][^>]*>(.*?)</div>', html, re.DOTALL | re.IGNORECASE)
    if research_nav:
        print("Research Nav found:", re.sub(r'\s+', ' ', research_nav.group(1))[:500])

    # Find headings and breadcrumb
    breadcrumbs = re.findall(r'<ol[^>]*breadcrumb[^>]*>(.*?)</ol>', html, re.DOTALL | re.IGNORECASE)
    if breadcrumbs:
        print("\nBreadcrumbs:", re.sub(r'<[^>]+>', ' ', breadcrumbs[0]).strip())

    # Find hero / banner / top intro section
    hero = re.search(r'<div[^>]*class=["\'][^"\']*(?:hero|banner|page-title|page-header|header-section)[^"\']*["\'][^>]*>(.*?)</div>', html, re.DOTALL | re.IGNORECASE)
    if hero:
        print("\nHero/Page Header found:", re.sub(r'<[^>]+>', ' ', hero.group(1))[:400].strip())

    # Find stat cards
    cards = re.findall(r'<div[^>]*class=["\']([^"\']*(?:stat-card|metric-card|kpi-card|card|summary-card|overview-card)[^"\']*)["\'][^>]*>(.*?)</div>', html, re.DOTALL | re.IGNORECASE)
    print(f"\nCards found: {len(cards)}")
    for cls, content in cards[:10]:
        clean_content = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', content)).strip()
        print(f"  Class: '{cls}' -> Content: {clean_content[:100]}")

    # Check color styles in CSS files from IITD
    # Let's inspect /static/css/research.css or /static/css/main.css or inline styles
    styles = re.findall(r'<style[^>]*>(.*?)</style>', html, re.DOTALL | re.IGNORECASE)
    print(f"\nInline <style> tags count: {len(styles)}")
    if styles:
        css_blob = "\n".join(styles)
        colors = set(re.findall(r'#(?:[0-9a-fA-F]{3}){1,2}\b|rgba?\([^)]+\)|var\(--[a-zA-Z0-9_\-]+\)', css_blob))
        print("CSS Colors/Variables in inline styles:", list(colors)[:30])
        # Find root variables
        root_vars = re.findall(r'(--[a-zA-Z0-9_\-]+)\s*:\s*([^;]+);', css_blob)
        print("Root CSS variables:", root_vars[:20])

def analyze_bhu_navigation_and_structure():
    with open('app/templates/index.html', 'r', encoding='utf-8') as f:
        html = f.read()

    print("\n=== BHU INDEX.HTML NAVIGATION & COMPONENTS ===")
    # Look for navigation bar / sidebar / menu
    navs = re.findall(r'<(?:nav|div|ul)[^>]+class=["\'][^"\']*(?:sidebar|navbar|nav-tabs|nav-pills|menu)[^"\']*["\'][^>]*>(.*?)</(?:nav|div|ul)>', html, re.DOTALL | re.IGNORECASE)
    print(f"Nav containers found: {len(navs)}")
    for i, n in enumerate(navs[:5]):
        items = re.findall(r'<(?:a|button|li)[^>]*>(.*?)</(?:a|button|li)>', n, re.DOTALL | re.IGNORECASE)
        print(f"  Nav Container {i}: {len(items)} items")
        for item in items[:6]:
            print("    -", re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', item)).strip())

    # Let's check how panes are switched in JS
    with open('app/static/js/dashboard.js', 'r', encoding='utf-8', errors='ignore') as f:
        js = f.read()
    print("\n=== DASHBOARD.JS INSPECTION ===")
    print("JS length:", len(js))
    # Look for pane switching logic
    switch_matches = re.findall(r'(?:showPane|switchTab|switchPane|activePane|pane-)[a-zA-Z0-9_]*', js)
    print("Pane switching functions / keywords:", set(switch_matches)[:20])

if __name__ == '__main__':
    analyze_iitd_details()
    analyze_bhu_navigation_and_structure()
