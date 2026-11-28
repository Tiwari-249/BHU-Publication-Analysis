# Banaras Hindu University (BHU)
## Institutional Research Analytics & Scientometric Intelligence Platform
### Comprehensive Analysis of 48,677 Scopus Publication Records (1903–2027)

---

## 1. Project Overview

This repository hosts the **BHU Institutional Research Analytics and Scientometric Intelligence Platform**, an enterprise-grade research analytics system designed for Banaras Hindu University. 

Built from 48,677 Scopus-indexed research publication records spanning 1903 to 2027, the platform provides institutional research intelligence across 15 distinct analytical modules, featuring multi-level drill-downs (University &rarr; Institute &rarr; Department &rarr; Researcher &rarr; Publication), interactive collaboration network visualizations, dynamic KPI scorecards, Latent Dirichlet Allocation (LDA) topic modeling, and full publication exploration with live CSV export.

---

## 2. Key Scientometric Highlights

| Metric | Empirical Value | Institutional Significance |
|:---|:---:|:---|
| **Consolidated Master Records** | **48,676** | 100.00% Preserved (Reconciled with 48,677 Excel Row Baseline) |
| **Verified Unique Publications** | **48,529** | 147 duplicate groups algorithmically identified & traced |
| **Total Citation Impact** | **1,093,423** | Citations accrued across global scientific literature |
| **Institutional h-index** | **291** | 291 publications with at least 291 citations each |
| **Identified Researchers** | **87,971** | Scopus Author profiles mapped to academic units |
| **Participating Academic Departments** | **110** | Across 17 Institutes, Faculties, and Schools |
| **Interdepartmental Collaborative Pubs** | **7,973** | 16.38% internal interdepartmental synergy (1,405 dept pairs) |
| **International Collaborations** | **10,698** | 21.98% co-authored with international institutions |
| **Open Access Share** | **25.79%** | Expanded from 9.8% (Period 1) to 42.3% (Period 3) |
| **Lotka's Law of Productivity** | **y = 60602.9 / x^1.91** | Inverse power-law fit with R&sup2; = 0.9846 |

---

## 3. Architecture & Directory Structure

```text
d:\Office Work_Varun\Antigravity\BHU Publication analysis\
├── BHU 1903-2012.csv               # Raw Dataset 1 (18,763 records) - Preserved Unaltered
├── BHU 2013-2022.csv               # Raw Dataset 2 (17,394 records) - Preserved Unaltered
├── BHU 2023-2027.csv               # Raw Dataset 3 (12,519 records) - Preserved Unaltered
├── requirements.txt                # Python environment specifications
├── README.md                       # Comprehensive system documentation
├── data/
│   └── processed/
│       ├── BHU_Scopus_Master_48677.csv           # Consolidated Master Dataset (554.5 MB)
│       ├── bhu_analytics.db                     # Indexed SQLite Production Database
│       ├── department_mapping.csv               # Standardized department mapping
│       ├── researcher_profiles.csv              # 87,971 researcher profiles with h-index
│       ├── collaboration_network.json           # Graph nodes, edges & community clusters
│       ├── top_collaborating_department_pairs.csv # Pairwise collaboration rankings
│       ├── dashboard_aggregates.json            # Pre-aggregated KPI & trend data
│       └── advanced_scientometrics.json         # Lotka's law, keywords & LDA topics
├── scripts/
│   ├── dept_rules.py                            # Regex institutional mapping rules
│   ├── 01_consolidate_master.py                 # Consolidation & duplicate governance
│   ├── 02_institutional_extraction.py           # Department, institute & collaboration mapping
│   ├── 03_researcher_analytics.py               # Author profiling, h-index & g-index
│   ├── 04_collaboration_network.py              # Network graph, centralities & modularity
│   ├── 05_advanced_scientometrics_lda.py        # Lotka's law & 10 LDA computational topics
│   ├── 06_precompute_aggregates.py              # Aggregates generation for instant UI loading
│   ├── 07_generate_reports.py                   # Automated report generation
│   ├── generate_all_reports.py                  # Formal Markdown audit reports
│   └── test_server_endpoints.py                 # Full Flask unit test suite
├── app/
│   ├── app.py                                   # Flask backend & REST API endpoints
│   ├── templates/
│   │   └── index.html                           # Single-Page Dashboard Interface (15 Panes)
│   └── static/
│       ├── css/style.css                        # BHU branding & responsive design
│       └── js/dashboard.js                      # Chart.js, Vis.js & interactive state
└── reports/
    ├── Reconciliation_and_Data_Integrity_Report.md # Baseline audit (48,677 reconciliation)
    ├── Data_Preservation_Audit.md                 # 100% preservation verification
    ├── Methodology_and_Data_Dictionary.md         # Mathematical definitions & data dictionary
    └── Institutional_Scientometric_Report.md      # Executive leadership scientometric report
```

---

## 4. How to Run the Dashboard Locally

### Prerequisites
- Python 3.10+ (Tested on Python 3.11.5)
- All required packages are listed in `requirements.txt`.

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Start the Web Dashboard
```bash
python app/app.py
```
By default, the server starts at:
```text
http://127.0.0.1:5000
```
Open your web browser and navigate to `http://127.0.0.1:5000` to interact with the platform.

### Step 3: Run Unit Tests
To verify all REST API endpoints:
```bash
python scripts/test_server_endpoints.py
```

---

## 5. Deployment Guide for Institutional Production

For university-wide institutional hosting:

### A. Production WSGI Server (Gunicorn)
```bash
pip install gunicorn
gunicorn --workers 4 --bind 0.0.0.0:8000 app.app:app
```

### B. Docker Containerization
Create a `Dockerfile`:
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "app/app.py"]
```
Build and run:
```bash
docker build -t bhu-research-dashboard .
docker run -p 5000:5000 bhu-research-dashboard
```

### C. Nginx Reverse Proxy
```nginx
server {
    listen 80;
    server_name research.bhu.ac.in;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

---

## 6. Regulatory & Accreditation Compliance

The metrics produced by this platform directly map to institutional ranking criteria:
- **NIRF (National Institutional Ranking Framework)**: Metric 2 (Research and Professional Practice - Publications, Quality of Publications, IPR, Footprint).
- **NAAC (National Assessment and Accreditation Council)**: Criterion 3 (Research, Innovations and Extension).
- **QS & Times Higher Education (THE)**: Research Productivity, Citations per Faculty, and International Research Network indicators.
