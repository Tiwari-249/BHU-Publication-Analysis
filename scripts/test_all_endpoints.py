import sys
import os
sys.path.insert(0, os.path.abspath('.'))
import json
from app.app import app

client = app.test_client()

def test_endpoint(url):
    response = client.get(url)
    status = response.status_code
    try:
        data = json.loads(response.data)
        summary = f"keys: {list(data.keys()) if isinstance(data, dict) else len(data)}"
    except Exception:
        summary = f"length: {len(response.data)} bytes"
    print(f"[{status}] {url} -> {summary}")
    assert status == 200, f"Failed on {url}"

print("=== Testing All Core & Enhanced Endpoints ===")
test_endpoint('/api/kpis')
test_endpoint('/api/annual_trends')
test_endpoint('/api/researchers?limit=5')
test_endpoint('/api/researcher/7103328080')
test_endpoint('/api/collaboration_network')
test_endpoint('/api/collaboration_pairs')
test_endpoint('/api/collaboration_edge?dept1=Department of Physics&dept2=Department of Chemistry')
test_endpoint('/api/department_collaboration_profile/Department of Botany')
test_endpoint('/api/subjects/summary')
test_endpoint('/api/subjects/matrix')
test_endpoint('/api/subjects/publications?subject=Chemistry&limit=5')
test_endpoint('/api/domains/summary')
test_endpoint('/api/domains/themes')
test_endpoint('/api/domains/publications?domain=Biological,%20Agricultural%20&%20Life%20Sciences&limit=5')
test_endpoint('/api/international/summary')
test_endpoint('/api/international/countries?limit=5')
test_endpoint('/api/indian/summary')
test_endpoint('/api/publications?limit=5')

print("\n=== ALL ENDPOINTS PASSED VERIFICATION ===")
