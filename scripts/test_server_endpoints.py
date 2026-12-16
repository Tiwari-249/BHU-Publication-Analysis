import sys
import os
import json

# Add repo root to path so both `app.app` and `api.index` import cleanly
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)
from app.app import app

client = app.test_client()

print("Testing Flask Application Endpoints...")

# Test 1: Root /
res = client.get('/')
print(f"GET / : Status {res.status_code} (HTML length: {len(res.data):,} bytes)")
assert res.status_code == 200

# Test 2: /api/kpis
res = client.get('/api/kpis')
data = json.loads(res.data)
print(f"GET /api/kpis : Status {res.status_code} | Total Records: {data['total_records']:,} | Citations: {data['total_citations']:,}")
assert res.status_code == 200
assert data['total_records'] == 48676

# Test 3: /api/annual_trends
res = client.get('/api/annual_trends')
trends = json.loads(res.data)
print(f"GET /api/annual_trends : Status {res.status_code} | Total years: {len(trends)} (Min: {trends[0]['year']}, Max: {trends[-1]['year']})")
assert res.status_code == 200

# Test 4: /api/departments
res = client.get('/api/departments')
depts = json.loads(res.data)
print(f"GET /api/departments : Status {res.status_code} | Total departments: {len(depts)} | Top: {depts[0]['Department']} ({depts[0]['publication_participations']:,} pubs)")
assert res.status_code == 200

# Test 5: /api/institutes
res = client.get('/api/institutes')
insts = json.loads(res.data)
inst_pubs = insts[0].get('Total_Publications', insts[0].get('publication_participations', 0))
print(f"GET /api/institutes : Status {res.status_code} | Total institutes: {len(insts)} | Top: {insts[0]['Institute']} ({inst_pubs:,} pubs)")
assert res.status_code == 200

# Test 6: /api/three_periods
res = client.get('/api/three_periods')
periods = json.loads(res.data)
print(f"GET /api/three_periods : Status {res.status_code} | Periods: {[p['period'] for p in periods]}")
assert res.status_code == 200

# Test 7: /api/researchers
res = client.get('/api/researchers?limit=5')
res_data = json.loads(res.data)
print(f"GET /api/researchers : Status {res.status_code} | Total: {res_data['total']:,} | First: {res_data['researchers'][0]['Author_Name']}")
assert res.status_code == 200

# Test 8: /api/collaboration_network
res = client.get('/api/collaboration_network')
net_data = json.loads(res.data)
print(f"GET /api/collaboration_network : Status {res.status_code} | Nodes: {len(net_data['nodes'])} | Edges: {len(net_data['edges'])}")
assert res.status_code == 200

# Test 9: /api/advanced_scientometrics
res = client.get('/api/advanced_scientometrics')
adv_data = json.loads(res.data)
print(f"GET /api/advanced_scientometrics : Status {res.status_code} | Lotka n: {adv_data['lotka_law']['exponent_n']} | Topics: {len(adv_data['topics'])}")
assert res.status_code == 200

# Test 10: /api/publications
res = client.get('/api/publications?limit=5&dup_filter=unique')
pubs_data = json.loads(res.data)
print(f"GET /api/publications : Status {res.status_code} | Total matching: {pubs_data['total']:,} | Top: {pubs_data['publications'][0]['Title'][:60]}...")
assert res.status_code == 200

# Test 11: /api/export/csv
res = client.get('/api/export/csv?limit=10')
print(f"GET /api/export/csv : Status {res.status_code} | Content-Type: {res.content_type} | Data size: {len(res.data):,} bytes")
assert res.status_code == 200

# Test 12: /api/international/summary
res = client.get('/api/international/summary')
intl_sum = json.loads(res.data)
print(f"GET /api/international/summary : Status {res.status_code} | Countries: {intl_sum['total_countries']} | Pubs: {intl_sum['total_international_publications']:,}")
assert res.status_code == 200
assert intl_sum['total_countries'] == 92

# Test 13: /api/international/countries
res = client.get('/api/international/countries')
intl_cnt = json.loads(res.data)
pubs_val = intl_cnt[0].get('collaborative_publications', intl_cnt[0].get('publications'))
print(f"GET /api/international/countries : Status {res.status_code} | Total list: {len(intl_cnt)} | Top: {intl_cnt[0]['country']} ({pubs_val} pubs)")
assert res.status_code == 200
assert len(intl_cnt) == 92

# Test 14: /api/international/regions
res = client.get('/api/international/regions')
intl_reg = json.loads(res.data)
print(f"GET /api/international/regions : Status {res.status_code} | Regions: {len(intl_reg)}")
assert res.status_code == 200

# Test 15: /api/international/network
res = client.get('/api/international/network')
intl_net = json.loads(res.data)
print(f"GET /api/international/network : Status {res.status_code} | Nodes: {len(intl_net['nodes'])} | Edges: {len(intl_net['edges'])}")
assert res.status_code == 200
assert len(intl_net['nodes']) > 10

# Test 16: /api/international/publications
res = client.get('/api/international/publications?country=United%20States&limit=5')
intl_pubs = json.loads(res.data)
print(f"GET /api/international/publications : Status {res.status_code} | US Pubs: {intl_pubs['total']:,}")
assert res.status_code == 200
assert intl_pubs['total'] > 1000

# Test 17: /api/indian/summary
res = client.get('/api/indian/summary')
ind_sum = json.loads(res.data)
inst_count = ind_sum.get('total_institutions', ind_sum.get('total_collaborating_institutions'))
joint_pubs = ind_sum.get('total_indian_collaborative_publications', ind_sum.get('total_collaborative_publications'))
print(f"GET /api/indian/summary : Status {res.status_code} | Insts: {inst_count:,} | Joint Pubs: {joint_pubs:,}")
assert res.status_code == 200

# Test 18: /api/indian/institutions
res = client.get('/api/indian/institutions?limit=5')
ind_inst = json.loads(res.data)
top_inst_pubs = ind_inst['institutions'][0].get('collaborative_publications', ind_inst['institutions'][0].get('publications'))
print(f"GET /api/indian/institutions : Status {res.status_code} | Total: {ind_inst['total']:,} | Top: {ind_inst['institutions'][0]['institution_name']} ({top_inst_pubs} pubs)")
assert res.status_code == 200

# Test 19: /api/indian/states
res = client.get('/api/indian/states')
ind_states = json.loads(res.data)
top_state_pubs = ind_states[0].get('collaborative_publications', ind_states[0].get('publications'))
print(f"GET /api/indian/states : Status {res.status_code} | States: {len(ind_states)} | Top: {ind_states[0]['state']} ({top_state_pubs} pubs)")
assert res.status_code == 200

# Test 20: /api/indian/types
res = client.get('/api/indian/types')
ind_types = json.loads(res.data)
print(f"GET /api/indian/types : Status {res.status_code} | Types: {len(ind_types)}")
assert res.status_code == 200

# Test 21: /api/indian/network
res = client.get('/api/indian/network')
ind_net = json.loads(res.data)
print(f"GET /api/indian/network : Status {res.status_code} | Nodes: {len(ind_net['nodes'])} | Edges: {len(ind_net['edges'])}")
assert res.status_code == 200
assert len(ind_net['nodes']) > 10

# Test 22: /api/indian/publications
res = client.get('/api/indian/publications?institution=University%20of%20Delhi&limit=5')
ind_pubs = json.loads(res.data)
print(f"GET /api/indian/publications : Status {res.status_code} | DU Pubs: {ind_pubs['total']:,}")
assert res.status_code == 200
assert ind_pubs['total'] > 500
assert res.status_code == 200
assert ind_pubs['total'] > 500

# Test 23: Verify Flask root/static/API url_map rules & vercel.json entrypoint alignment
with open(os.path.join(repo_root, 'vercel.json'), 'r', encoding='utf-8') as vf:
    vj = json.load(vf)
assert vj['builds'][0]['src'] == 'app/app.py'
assert vj['routes'][0]['dest'] == 'app/app.py'
registered_rules = {r.rule for r in app.url_map.iter_rules()}
for required_rule in ['/', '/favicon.ico', '/static/<path:filename>', '/api/researchers', '/api/year_wise/departments', '/api/year_wise/compare']:
    assert required_rule in registered_rules, f"Missing Flask route: {required_rule}"

# Test 24: Static assets & exports
for asset_url in ['/static/css/style.css', '/static/js/dashboard.js', '/static/images/bhu_logo.png', '/api/export/institutional_report_docx', '/api/export/institutional_report_excel']:
    r = client.get(asset_url)
    assert r.status_code == 200, f"{asset_url} returned {r.status_code}"
    assert len(r.data) > 0
print("GET static assets & institutional exports : Status 200")

# Test 25: /api/filter_options & /api/department/<dept>
res = client.get('/api/filter_options')
assert res.status_code == 200
fo = json.loads(res.data)
assert len(fo['departments']) >= 100 and len(fo['institutes']) >= 15
res = client.get('/api/department/Department%20of%20Physics')
assert res.status_code == 200
dept_det = json.loads(res.data)
assert len(dept_det['top_researchers']) > 0 and len(dept_det['top_publications']) > 0
print("GET /api/filter_options & /api/department/Department of Physics : Status 200")

# Test 26: /api/researchers pagination, search, department filter, sort & /api/researcher/<id>
r_p1 = json.loads(client.get('/api/researchers?page=1&limit=10&sort_by=publications').data)
r_p2 = json.loads(client.get('/api/researchers?page=2&limit=10&sort_by=publications').data)
assert r_p1['total'] == 87971 and len(r_p1['researchers']) == 10 and len(r_p2['researchers']) == 10
assert r_p1['researchers'][0]['Author_ID'] != r_p2['researchers'][0]['Author_ID']
r_filt = json.loads(client.get('/api/researchers?search=shyam&department=Department%20of%20Medicine&sort_by=h_index&limit=10').data)
assert r_filt['total'] >= 1
r_det = client.get(f"/api/researcher/{r_p1['researchers'][0]['Author_ID']}")
assert r_det.status_code == 200 and len(json.loads(r_det.data)['publications']) > 0
print("GET /api/researchers filters, pagination & detail : Status 200")

# Test 27: Year-Wise Summary, Entities, Tables, Compare & CSV export
yw_sum = json.loads(client.get('/api/year_wise/summary').data)
yw_ent = json.loads(client.get('/api/year_wise/entities').data)
assert len(yw_ent['department']) == 111 and len(yw_ent['faculty']) == 14 and len(yw_ent['institute']) == 18
yw_dept = json.loads(client.get('/api/year_wise/departments?page=1&limit=10&start_year=1990&end_year=2026').data)
yw_fac = json.loads(client.get('/api/year_wise/faculties?page=1&limit=10').data)
yw_inst = json.loads(client.get('/api/year_wise/institutes?page=1&limit=10').data)
assert yw_dept['total'] == 2498 and yw_fac['total'] == 605 and yw_inst['total'] == 656
top6 = yw_sum['top_departments'][:6]
cmp_qs = '&'.join(f'units={u}' for u in top6)
yw_cmp = json.loads(client.get(f'/api/year_wise/compare?level=department&start_year=1990&end_year=2026&{cmp_qs}').data)
assert len(yw_cmp) == 222
yw_csv = client.get('/api/export/year_wise_csv?level=department')
assert yw_csv.status_code == 200 and b'Department' in yw_csv.data[:200]
print("GET /api/year_wise/* & CSV export : Status 200")

# Test 28: Subjects, Domains & Themes
assert client.get('/api/subjects/summary').status_code == 200
assert client.get('/api/domains/summary').status_code == 200
dom_pubs = json.loads(client.get('/api/domains/publications?theme=cancer&limit=5').data)
assert dom_pubs['total'] > 0
print(f"GET /api/subjects/* & /api/domains/* : Status 200 | Cancer theme pubs: {dom_pubs['total']:,}")

# Test 29: Compressed DB (.db.gz) runtime extraction parity & missing-DB sanitized error handling
import app.app as app_mod
import tempfile
from pathlib import Path
orig_db, orig_gz, orig_rt, orig_proc = app_mod.DB_PATH, app_mod.COMPRESSED_DB_PATH, app_mod.RUNTIME_DB_PATH, app_mod.PROCESSED_DIR
try:
    with tempfile.TemporaryDirectory() as td:
        app_mod.DB_PATH = Path(td) / 'absent.db'
        app_mod.RUNTIME_DB_PATH = Path(td) / 'runtime.db'
        r_gz = client.get('/api/publications?limit=5&dup_filter=unique')
        assert r_gz.status_code == 200
        d_gz = json.loads(r_gz.data)
        assert d_gz['total'] == 48529, f"Expected 48529 unique pubs from .db.gz, got {d_gz['total']}"
        r_gz_res = json.loads(client.get('/api/researchers?limit=5').data)
        assert r_gz_res['total'] == 87971
        r_gz_cmp = json.loads(client.get(f'/api/year_wise/compare?level=department&start_year=1990&end_year=2026&{cmp_qs}').data)
        assert len(r_gz_cmp) == 222

        # Missing DB & missing seed files must return sanitized JSON 500 without leaking filesystem paths
        app_mod.COMPRESSED_DB_PATH = Path(td) / 'absent.db.gz'
        app_mod.PROCESSED_DIR = Path(td)
        app_mod.RUNTIME_DB_PATH = Path(td) / 'missing_runtime.db'
        r_err = client.get('/api/researchers?limit=5')
        assert r_err.status_code == 500
        err_json = json.loads(r_err.data)
        assert 'error' in err_json and td not in err_json['error']
        print("GET .db.gz runtime fallback & sanitized 500 check : PASSED")
finally:
    app_mod.DB_PATH, app_mod.COMPRESSED_DB_PATH, app_mod.RUNTIME_DB_PATH, app_mod.PROCESSED_DIR = orig_db, orig_gz, orig_rt, orig_proc

print("\nALL 29 FLASK ENDPOINT & RUNTIME TESTS PASSED WITH 100% SUCCESS!")
