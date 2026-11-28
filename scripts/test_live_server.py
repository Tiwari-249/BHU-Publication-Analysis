import urllib.request
import json

base_url = 'http://127.0.0.1:5000'

def probe(endpoint):
    url = base_url + endpoint
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as resp:
        status = resp.status
        content = resp.read()
        try:
            data = json.loads(content)
            info = f"keys: {list(data.keys()) if isinstance(data, dict) else len(data)}"
        except Exception:
            info = f"length: {len(content)} bytes"
        print(f"[{status}] {endpoint} -> {info}")

print("=== Probing Live Flask Server on port 5000 ===")
probe('/')
probe('/api/kpis')
probe('/api/institutes')
probe('/api/researchers?limit=5')
probe('/api/year_wise/summary')
probe('/api/year_wise/departments?year=2024&limit=5')
probe('/api/year_wise/faculties?year=2024&limit=5')
probe('/api/year_wise/institutes?year=2024&limit=5')
probe('/api/year_wise/compare?level=department&units=Department+of+Physics&start_year=2015&end_year=2025')
probe('/api/international/countries?limit=5')

print("\n=== LIVE SERVER VALIDATION SUCCESSFUL ===")
