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

print("=== Testing Year-Wise & Institute Endpoints ===")
test_endpoint('/api/kpis')
test_endpoint('/api/institutes')
test_endpoint('/api/year_wise/summary')
test_endpoint('/api/year_wise/departments?year=2024&limit=5')
test_endpoint('/api/year_wise/faculties?year=2024&limit=5')
test_endpoint('/api/year_wise/institutes?year=2024&limit=5')
test_endpoint('/api/year_wise/compare?level=department&units=Department+of+Physics&units=Department+of+Chemistry&start_year=2015&end_year=2025')
test_endpoint('/api/export/year_wise_csv?level=department&year=2024')

print("\n=== ALL YEAR-WISE ENDPOINTS PASSED ===")
