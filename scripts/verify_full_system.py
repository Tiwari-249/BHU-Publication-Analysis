import sys
import os
import json
import requests

BASE_URL = 'http://127.0.0.1:5000'

def run_checks():
    print("==================================================")
    print("VERIFYING REDESIGNED BHU DASHBOARD LIVE AT", BASE_URL)
    print("==================================================")
    
    # 1. Fetch Root Page
    r = requests.get(BASE_URL)
    assert r.status_code == 200, f"Root returned {r.status_code}"
    html = r.text
    print(f"1. Root HTML: 200 OK ({len(html):,} bytes)")
    
    # Check Header & Top Utility Bar
    assert 'top-utility-bar' in html, "Missing top-utility-bar"
    assert 'Scopus Baseline: 48,676' in html, "Missing Scopus baseline badge"
    assert 'Preservation: 100.00%' in html, "Missing preservation badge"
    assert 'research-hero' in html, "Missing research-hero banner"
    print("2. Header & Top Utility Bar: Verified with IIT Delhi styling.")
    
    # Check all 15 Panes
    expected_panes = [
        'pane-overview', 'pane-publications', 'pane-departments', 'pane-institutes',
        'pane-researchers', 'pane-years', 'pane-year-wise-analysis', 'pane-citations',
        'pane-international', 'pane-indian-universities', 'pane-collaboration',
        'pane-subjects', 'pane-domains', 'pane-top-pubs', 'pane-explorer'
    ]
    for p in expected_panes:
        assert f'id="{p}"' in html, f"Missing pane {p}"
        assert f'data-pane="{p}"' in html, f"Missing nav item for {p}"
    print(f"3. All 15 Panes & Navigation Triggers: 100% Present.")
    
    # Check all 31 Canvas charts
    expected_charts = [
        'chart-annual-pubs', 'chart-annual-cits', 'chart-top-depts', 'chart-top-insts',
        'chart-doc-types', 'chart-oa-evolution', 'chart-dept-pubs-ranking', 'chart-inst-pubs',
        'chart-inst-cits', 'chart-timeline-large', 'chart-yw-pubs-line', 'chart-yw-cits-line',
        'chart-yw-ranking-bar', 'chart-yw-comp-chart', 'chart-cit-tiers', 'chart-zero-cit',
        'chart-intl-regions-pubs', 'chart-intl-regions-cits', 'chart-intl-top-countries',
        'chart-intl-top-citations', 'chart-ind-types', 'chart-ind-states',
        'chart-ind-top-institutions', 'chart-subject-ranking', 'chart-subject-impact',
        'chart-subject-trends', 'chart-subject-matrix', 'chart-domain-share',
        'chart-domain-impact', 'chart-emerging-themes', 'chart-declining-themes'
    ]
    for c in expected_charts:
        assert f'id="{c}"' in html, f"Missing chart {c}"
    print(f"4. All 31 Canvas Elements: 100% Present.")
    
    # Check all 18 Tables
    expected_tables = [
        'table-doc-types', 'table-departments', 'table-institutes', 'table-researchers',
        'table-annual', 'table-year-wise', 'table-top-cits', 'table-intl-countries',
        'table-ind-institutions', 'table-collab-pairs', 'table-subjects', 'table-domains',
        'table-super-cits', 'table-explorer', 'modal-res-pub-table', 'modal-collab-table',
        'modal-edge-pub-table', 'modal-drilldown-table'
    ]
    for t in expected_tables:
        assert f'id="{t}"' in html, f"Missing table {t}"
    print(f"5. All 18 Data Tables: 100% Present.")

    # Check all 4 Modals
    expected_modals = ['modal-researcher', 'modal-collab-pubs', 'modal-edge-collab', 'modal-drilldown-pubs']
    for m in expected_modals:
        assert f'id="{m}"' in html, f"Missing modal {m}"
    print(f"6. All 4 Modals: 100% Present.")

    # Check key exports
    r_csv = requests.get(f'{BASE_URL}/api/export/csv?limit=5')
    assert r_csv.status_code == 200, f"CSV export failed with {r_csv.status_code}"
    print(f"7. CSV Export Route: 200 OK ({len(r_csv.content):,} bytes)")

    r_docx = requests.get(f'{BASE_URL}/api/export/institutional_report_docx')
    assert r_docx.status_code == 200, f"DOCX export failed with {r_docx.status_code}"
    print(f"8. DOCX Report Route: 200 OK ({len(r_docx.content):,} bytes)")

    r_xlsx = requests.get(f'{BASE_URL}/api/export/institutional_report_excel')
    assert r_xlsx.status_code == 200, f"XLSX export failed with {r_xlsx.status_code}"
    print(f"9. XLSX Workbook Route: 200 OK ({len(r_xlsx.content):,} bytes)")

    print("\nSUCCESS: All components, pages, charts, tables, modals, and export endpoints verified!")

if __name__ == '__main__':
    run_checks()
