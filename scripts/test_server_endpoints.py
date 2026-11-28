import sys
import os
import json

# Add app to path
sys.path.append('app')
from app import app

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

print("\nALL 22 FLASK ENDPOINT UNIT TESTS PASSED WITH 100% SUCCESS!")
