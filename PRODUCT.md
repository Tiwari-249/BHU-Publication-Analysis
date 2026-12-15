# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

*Inferred from [README.md](README.md) and [MASTER PROMPT.md](MASTER%20PROMPT.md) (exact primary audience was not explicitly narrowed during init):*
- Banaras Hindu University (BHU) institutional leadership, IQAC, and accreditation/ranking teams preparing NIRF, NAAC, QS, and Times Higher Education (THE) submissions.
- Deans, Institute/Faculty heads, and Heads of Departments reviewing unit-level scholarly output, citation impact, and collaborations.
- Individual BHU researchers and analysts exploring publication records, author h-index profiles, and collaboration networks.

## Product Purpose

Provide a permanent, interactive Institutional Research Analytics and Scientometric Intelligence Platform for Banaras Hindu University built on 48,677 Scopus-indexed publication records spanning 1903–2027. Success means enabling multi-level evaluation (University, Institute/Faculty/School, Department, Researcher, Year-wise, and Publication) alongside exportable audit and reporting deliverables without altering the underlying source records.

## Positioning

A BHU-specific, reconciliation-audited scientometric intelligence platform combining a read-only indexed SQLite database (`data/processed/bhu_analytics.db`), precomputed aggregate JSON datasets, and multi-tier institutional hierarchy mapping (17 Institutes/Faculties and 110 Departments) tailored to Indian and global ranking frameworks (NIRF, NAAC, QS, THE).

## Operating Context

- **Local execution:** Python 3.10+ Flask application launched via `python app/app.py` (default `http://127.0.0.1:5000`).
- **Cloud deployment:** Serverless Python deployment configured via `vercel.json` (`app/app.py` with `data/processed/**` bundled).
- **Analytical workflows:** Interactive exploration across 9 active dashboard panes in `app/templates/index.html` (`pane-overview`, `pane-publications`, `pane-departments`, `pane-institutes`, `pane-researchers`, `pane-years`, `pane-year-wise-analysis`, `pane-international`, `pane-indian-universities`), plus REST API endpoints in `app/app.py`, CSV exports (`/api/export/csv`, `/api/export/year_wise_csv`), and institutional `.docx` / `.xlsx` exports.
- **Data pipeline:** Offline Python ETL and verification scripts in `scripts/` (`01_consolidate_master.py` through `07_generate_reports.py` and `test_server_endpoints.py`).

## Capabilities and Constraints

- **Must preserve (user-confirmed):**
  - Official Banaras Hindu University (BHU) name, emblem/logo assets (`app/static/images/`), and the 17 Institutes/Faculties and 110 Departments organizational hierarchy.
  - Full compatibility with both Vercel deployment (`vercel.json`, bundling `data/processed/**`) and local Flask execution (`python app/app.py`).
- **Technical & data constraints (repo-verified):**
  - Backend serves precomputed JSON files (`dashboard_aggregates.json`, `advanced_scientometrics.json`, `collaboration_network.json`, `international_collaboration.json`, `indian_collaboration.json`, `subject_analytics.json`, `domain_analytics.json`, `year_wise_analytics.json`) alongside read-only SQLite queries (`mode=ro`) against `data/processed/bhu_analytics.db`.
  - Raw source CSVs (`BHU 1903-2012.csv`, `BHU 2013-2022.csv`, `BHU 2023-2027.csv`) remain unaltered.
  - **Open/unconfirmed:** Whether exact baseline headline KPIs (e.g., 48,676 consolidated records / 48,677 baseline, 1,093,423 citations, h-index 291) or specific accessibility standards (e.g., WCAG AA) are strict product invariants for all future changes.

## Brand Commitments

- **Official identity:** Banaras Hindu University (BHU) — Research Analytics Platform.
- **Preserved visual assets:** `app/static/images/bhu_logo.png`, `bhu_logo.jpg`, `bhu_emblem_badge.png`, `bhu_emblem_transparent.png`, `bhu_full_banner.png`.

## Evidence on Hand

- **Source datasets:** `BHU 1903-2012.csv`, `BHU 2013-2022.csv`, `BHU 2023-2027.csv`.
- **Processed data & DB:** `data/processed/bhu_analytics.db` and precomputed JSON/CSV files in `data/processed/`.
- **Audit & methodology reports:** `reports/Reconciliation_and_Data_Integrity_Report.md`, `reports/Data_Preservation_Audit.md`, `reports/Methodology_and_Data_Dictionary.md`, `reports/Institutional_Scientometric_Report.md`.
- **Exported reports:** `app/static/exports/BHU_Organizational_Research_Performance_Report_1903_2027.docx` and `.xlsx`.
- **Absences not to fabricate:** Live/post-snapshot Scopus records beyond the consolidated 48,677-record baseline, external researcher testimonials, or unverified ranking scores.

## Product Principles

*Inferred from repository documentation and architecture:*
1. **Data integrity and traceability first:** Analytical views, filters, and exports must reconcile faithfully with the processed Scopus master database without silent omissions or fabricated metrics.
2. **Institutional hierarchy as the primary lens:** Metrics and drill-downs consistently connect University, Institute/Faculty, Department, Researcher, and Publication levels.
3. **Dual-environment reliability:** Changes to frontend templates, static assets, or Flask routes must run cleanly both locally (`python app/app.py`) and in Vercel's serverless bundle (`vercel.json`).
4. **Actionable reporting:** Interactive exploration should pair directly with exportable outputs (CSV, Excel, Word) suitable for institutional audits and ranking submissions.
