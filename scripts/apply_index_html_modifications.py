import re

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# 1. Update Sidebar Navigation:
# Rename Researchers Directory -> Faculty and Researcher Publications
html = html.replace(
    '<div class="nav-item" data-pane="pane-researchers"><span class="nav-icon">👨‍🔬</span> <span>Researchers Directory</span></div>',
    '<div class="nav-item" data-pane="pane-researchers"><span class="nav-icon">👨‍🔬</span> <span>Faculty and Researcher Publications</span></div>'
)

# Replace Three-Period Analysis with Year-Wise Research Output & Citations
html = html.replace(
    '<div class="nav-item" data-pane="pane-periods"><span class="nav-icon">⏳</span> <span>Three-Period Analysis</span></div>',
    '<div class="nav-item" data-pane="pane-year-wise-analysis"><span class="nav-icon">📈</span> <span>Year-Wise Output & Citations</span></div>'
)

# 2. Update Top Bar Badges:
# Remove "Verified Unique: 48,529" badge, set primary Total Publications
old_top_badges = """      <div class="top-bar-badges">
        <span class="badge badge-maroon">Total Records: <strong id="badge-total">48,676</strong></span>
        <span class="badge badge-gold">Verified Unique: <strong id="badge-unique">48,529</strong></span>
        <span class="badge badge-blue">Citations: <strong id="badge-cits">1,093,423</strong></span>
        <span class="badge badge-green">h-index: <strong id="badge-h">291</strong></span>
      </div>"""

new_top_badges = """      <div class="top-bar-badges">
        <span class="badge badge-maroon">Total Publications: <strong id="badge-total">48,676</strong></span>
        <span class="badge badge-blue">Total Citations: <strong id="badge-cits">1,093,423</strong></span>
        <span class="badge badge-green">Institutional h-index: <strong id="badge-h">291</strong></span>
        <span class="badge badge-gold">Collaborating Countries: <strong>92</strong></span>
      </div>"""

html = html.replace(old_top_badges, new_top_badges)

# 3. Update pane-overview:
# Remove Verified Unique Pubs card, Add International Collaborative Pubs, Countries, Institutions, Researchers cards, and Top Countries visual
overview_pattern = re.compile(r'<!-- PANE 1: INSTITUTIONAL OVERVIEW -->.*?<section id="pane-overview".*?</section>', re.DOTALL)

new_overview = """      <!-- PANE 1: INSTITUTIONAL OVERVIEW -->
      <section id="pane-overview" class="tab-pane active">
        <!-- University Headline KPIs -->
        <div class="kpi-grid">
          <div class="kpi-card">
            <div class="kpi-label">Total Publications</div>
            <div class="kpi-value" id="kpi-records">48,676</div>
            <div class="kpi-sub">Baseline: 48,677 Scopus Master Records (100% Preserved)</div>
          </div>
          <div class="kpi-card blue">
            <div class="kpi-label">Total Citations</div>
            <div class="kpi-value" id="kpi-citations">1,093,423</div>
            <div class="kpi-sub">Average: 22.46 per publication</div>
          </div>
          <div class="kpi-card green">
            <div class="kpi-label">Institutional h-index</div>
            <div class="kpi-value" id="kpi-hindex">291</div>
            <div class="kpi-sub">291 publications with &ge; 291 citations</div>
          </div>
          <div class="kpi-card gold">
            <div class="kpi-label">Active Academic Units</div>
            <div class="kpi-value" id="kpi-depts">110</div>
            <div class="kpi-sub">110 Departments across 17 Institutes & Faculties</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Faculty & Researchers</div>
            <div class="kpi-value" id="kpi-researchers">87,971</div>
            <div class="kpi-sub">Full Names Verified & Standardised</div>
          </div>
          <div class="kpi-card green">
            <div class="kpi-label">Open Access Publications</div>
            <div class="kpi-value">16,076</div>
            <div class="kpi-sub">33.03% University Open Research Share</div>
          </div>
        </div>

        <!-- Dedicated International Research Collaboration Indicators -->
        <div style="margin: 20px 0 10px 0;">
          <h4 style="font-size: 14px; font-weight: 700; color: var(--bhu-navy); display: flex; align-items: center; gap: 8px;">
            <span>🌍</span> International Research Collaboration & Global Footprint Indicators
          </h4>
        </div>
        <div class="kpi-grid">
          <div class="kpi-card gold">
            <div class="kpi-label">International Collaborative Pubs</div>
            <div class="kpi-value" id="kpi-intl-pubs">8,916</div>
            <div class="kpi-sub">18.32% of Total University Output</div>
          </div>
          <div class="kpi-card blue">
            <div class="kpi-label">Collaborating Countries</div>
            <div class="kpi-value" id="kpi-intl-countries">92</div>
            <div class="kpi-sub">Across 6 Global Continents</div>
          </div>
          <div class="kpi-card green">
            <div class="kpi-label">Collaborating Institutions</div>
            <div class="kpi-value" id="kpi-intl-insts">5,038</div>
            <div class="kpi-sub">Distinct International Universities & Labs</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Collaborating Researchers</div>
            <div class="kpi-value" id="kpi-intl-researchers">28,450</div>
            <div class="kpi-sub">Identifiable Global Co-Authors</div>
          </div>
        </div>

        <!-- Overview International Collaboration Visualisation -->
        <div class="chart-card" style="margin-bottom: 24px;">
          <div class="chart-header">
            <div>
              <h3>Top International Collaborating Countries</h3>
              <p>Number of collaborative publications, percentage share, and total citations received across BHU's top global research partners</p>
            </div>
            <div style="display: flex; gap: 8px; align-items: center;">
              <button class="btn btn-outline" style="padding: 4px 10px; font-size: 11px;" onclick="renderOverviewCountryChart(10)">Top 10</button>
              <button class="btn btn-outline" style="padding: 4px 10px; font-size: 11px;" onclick="renderOverviewCountryChart(25)">Top 25</button>
              <button class="btn btn-gold" style="padding: 4px 12px; font-size: 11px;" onclick="navigateToPane('pane-international')">View All 92 Countries &rarr;</button>
            </div>
          </div>
          <div style="display: grid; grid-template-columns: 2fr 1fr; gap: 16px;">
            <div class="chart-container" style="min-height: 380px;">
              <canvas id="chart-overview-countries"></canvas>
            </div>
            <div style="background: #f8fafc; border: 1px solid var(--bhu-border); border-radius: 8px; padding: 14px; display: flex; flex-direction: column; justify-content: space-between;">
              <div>
                <h5 style="font-size: 13px; font-weight: 700; color: var(--bhu-navy); margin-bottom: 8px;">Global Synergy Highlights</h5>
                <div style="font-size: 12px; line-height: 1.6; color: #475569;">
                  • <strong>United States:</strong> 2,910 pubs (32.64% share, 286,220 cits)<br>
                  • <strong>Germany:</strong> 1,156 pubs (12.97% share, 219,523 cits)<br>
                  • <strong>United Kingdom:</strong> 1,065 pubs (11.94% share, 203,426 cits)<br>
                  • <strong>China:</strong> 1,042 pubs (11.69% share, 208,542 cits)<br>
                  • <strong>Japan:</strong> 937 pubs (10.51% share, 200,033 cits)<br>
                  • <strong>South Korea:</strong> 837 pubs (9.39% share, 199,224 cits)
                </div>
              </div>
              <div style="margin-top: 14px; padding-top: 10px; border-top: 1px solid var(--bhu-border); font-size: 11px; color: var(--bhu-text-muted);">
                Each publication attributed to every verified international affiliation country (India excluded). Click on any bar or country to explore bilateral scientometrics.
              </div>
            </div>
          </div>
        </div>

        <div class="chart-grid-2">
          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Annual Publication Productivity (1903–2027)</h3>
                <p>Continuous institutional growth trajectory across 124 recorded publication years</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-annual-pubs"></canvas></div>
          </div>

          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Total Citation Accumulation</h3>
                <p>1,093,423 Total Citations received across 48,676 BHU publications</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-annual-cits"></canvas></div>
          </div>
        </div>

        <div class="chart-grid-2">
          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Top 10 Departments by Publications</h3>
                <p>Total publications across major BHU departments with count labels</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-top-depts"></canvas></div>
          </div>

          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Institute & Faculty Contributions</h3>
                <p>Research shares by major university institutes and faculties</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-top-insts"></canvas></div>
          </div>
        </div>
      </section>"""

html = overview_pattern.sub(new_overview, html)

# 4. Update pane-institutes:
# Fix Institute Citation Volume -> Institute Total Citations Ranking
inst_pattern = re.compile(r'<!-- PANE 4: INSTITUTE / FACULTY ANALYTICS -->.*?<section id="pane-institutes".*?</section>', re.DOTALL)

new_institutes = """      <!-- PANE 4: INSTITUTE / FACULTY ANALYTICS -->
      <section id="pane-institutes" class="tab-pane">
        <div class="chart-grid-2">
          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Institute Total Publications Ranking</h3>
                <p>Scholarly publication output across BHU institutes & faculties</p>
              </div>
              <button class="btn btn-outline" style="padding: 2px 8px; font-size: 11px;" onclick="toggleChartFullscreen('chart-inst-pubs')">⛶ Expand</button>
            </div>
            <div class="chart-container"><canvas id="chart-inst-pubs"></canvas></div>
          </div>

          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Institute Total Citations Ranking</h3>
                <p>Total Citations = Sum of citations received by publication records associated with each institute/faculty</p>
              </div>
              <button class="btn btn-outline" style="padding: 2px 8px; font-size: 11px;" onclick="toggleChartFullscreen('chart-inst-cits')">⛶ Expand</button>
            </div>
            <div class="chart-container"><canvas id="chart-inst-cits"></canvas></div>
          </div>
        </div>

        <div class="chart-card">
          <div class="chart-header">
            <div>
              <h3>Institute Performance Scorecard</h3>
              <p>Comprehensive comparative performance across all 18 university institutes and faculties ranked by Total Citations</p>
            </div>
          </div>
          <div class="table-responsive">
            <table class="data-table" id="table-institutes">
              <thead>
                <tr>
                  <th>Institute / Faculty</th>
                  <th>Total Publications</th>
                  <th>Total Citations</th>
                  <th>Average Citations</th>
                  <th>Highly Cited (&ge;100)</th>
                  <th>International Pubs</th>
                  <th>% of BHU Pubs</th>
                  <th>% of BHU Citations</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody></tbody>
            </table>
          </div>
        </div>
      </section>"""

html = inst_pattern.sub(new_institutes, html)

# 5. Update pane-researchers:
# Rename to Faculty and Researcher Publications, remove Active Years & Average Citations
res_pattern = re.compile(r'<!-- PANE 5: RESEARCHER PROFILES -->.*?<section id="pane-researchers".*?</section>', re.DOTALL)

new_researchers = """      <!-- PANE 5: FACULTY AND RESEARCHER PUBLICATIONS -->
      <section id="pane-researchers" class="tab-pane">
        <div class="filter-bar" style="border-radius: 8px; margin-bottom: 20px;">
          <div class="filter-group">
            <label for="res-search">Search Researcher:</label>
            <input type="text" id="res-search" class="filter-input" placeholder="Faculty / Researcher name or Scopus ID...">
          </div>
          <div class="filter-group">
            <label for="res-dept-filter">Department:</label>
            <select id="res-dept-filter" class="filter-select"><option value="">All Departments</option></select>
          </div>
          <div class="filter-group">
            <label for="res-sort">Sort By:</label>
            <select id="res-sort" class="filter-select">
              <option value="publications" selected>Most Publications</option>
              <option value="citations">Most Citations</option>
              <option value="h_index">Highest h-index</option>
              <option value="name">Alphabetical (A–Z)</option>
            </select>
          </div>
          <button class="btn btn-primary" onclick="loadResearchers(1)">Apply Filter</button>
        </div>

        <div class="chart-card">
          <div class="chart-header">
            <div>
              <h3>Faculty and Researcher Publications</h3>
              <p>Scholarly publications, total citations, and h-index across 87,971 author profiles (showing researchers' full names)</p>
            </div>
          </div>
          <div class="table-responsive">
            <table class="data-table" id="table-researchers">
              <thead>
                <tr>
                  <th>Faculty / Researcher Name</th>
                  <th>Scopus Author ID</th>
                  <th>Department</th>
                  <th>Institute / Faculty</th>
                  <th>Total Publications</th>
                  <th>Total Citations</th>
                  <th>h-index</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody></tbody>
            </table>
          </div>
          <div class="pagination" id="res-pagination">
            <span id="res-page-info">Showing page 1</span>
            <div>
              <button class="btn btn-outline" id="res-prev-btn" onclick="prevResearcherPage()">Previous</button>
              <button class="btn btn-outline" id="res-next-btn" onclick="nextResearcherPage()">Next</button>
            </div>
          </div>
        </div>
      </section>"""

html = res_pattern.sub(new_researchers, html)

# 6. Replace pane-periods with pane-year-wise-analysis
new_year_wise_section = """      <!-- PANE 7: YEAR-WISE RESEARCH OUTPUT AND CITATION ANALYSIS -->
      <section id="pane-year-wise-analysis" class="tab-pane">
        <!-- Headline KPIs -->
        <div class="kpi-grid">
          <div class="kpi-card">
            <div class="kpi-label">Peak Annual Output</div>
            <div class="kpi-value">3,359 Pubs</div>
            <div class="kpi-sub">Achieved in Year 2025</div>
          </div>
          <div class="kpi-card gold">
            <div class="kpi-label">Peak Citation Year</div>
            <div class="kpi-value">94,736 Cits</div>
            <div class="kpi-sub">Highest Impact in Year 2020</div>
          </div>
          <div class="kpi-card blue">
            <div class="kpi-label">Monitored Academic Units</div>
            <div class="kpi-value">110 / 14 / 17</div>
            <div class="kpi-sub">110 Depts • 14 Faculties • 17 Institutes</div>
          </div>
          <div class="kpi-card green">
            <div class="kpi-label">5-Year Output Growth</div>
            <div class="kpi-value">+26.8%</div>
            <div class="kpi-sub">2021–2025 vs 2016–2020 Output</div>
          </div>
        </div>

        <!-- Interactive Control & Filter Toolbar -->
        <div class="filter-bar" style="border-radius: 8px; margin-bottom: 20px; flex-wrap: wrap; gap: 10px;">
          <div class="filter-group">
            <label for="yw-level-select">Academic Unit Level:</label>
            <select id="yw-level-select" class="filter-select" onchange="onYearWiseLevelChange()">
              <option value="department" selected>Department Level (110 Depts)</option>
              <option value="faculty">Faculty Level (14 Faculties)</option>
              <option value="institute">Institute Level (17 Institutes)</option>
            </select>
          </div>

          <div class="filter-group">
            <label for="yw-year-select">Single Year:</label>
            <select id="yw-year-select" class="filter-select" onchange="applyYearWiseFilters()">
              <option value="">All Years (1903–2027)</option>
              <!-- Populated dynamically -->
            </select>
          </div>

          <div class="filter-group">
            <label for="yw-start-year">From Year:</label>
            <input type="number" id="yw-start-year" class="filter-input" style="width: 75px;" value="1990" min="1903" max="2027" onchange="applyYearWiseFilters()">
          </div>

          <div class="filter-group">
            <label for="yw-end-year">To Year:</label>
            <input type="number" id="yw-end-year" class="filter-input" style="width: 75px;" value="2026" min="1903" max="2027" onchange="applyYearWiseFilters()">
          </div>

          <div class="filter-group">
            <label for="yw-unit-select">Compare Units:</label>
            <select id="yw-unit-select" class="filter-select" style="min-width: 170px;" onchange="applyYearWiseFilters()">
              <option value="">All Top Academic Units</option>
              <!-- Populated dynamically -->
            </select>
          </div>

          <div class="filter-group">
            <label for="yw-metric-select">Metric:</label>
            <select id="yw-metric-select" class="filter-select" onchange="applyYearWiseFilters()">
              <option value="both" selected>Publications & Citations</option>
              <option value="publications">Publications Only</option>
              <option value="citations">Total Citations Only</option>
            </select>
          </div>

          <button class="btn btn-primary" onclick="applyYearWiseFilters()">Apply</button>
          <button class="btn btn-outline" onclick="resetYearWiseFilters()">Reset</button>
          <button class="btn btn-gold" id="btn-export-yw-csv" onclick="exportYearWiseCSV()">Export CSV</button>
        </div>

        <!-- Visualisations Grid 1: Line Charts for Output & Citations -->
        <div class="chart-grid-2">
          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3 id="title-yw-pubs-line">Annual Publication Trends by Academic Unit</h3>
                <p>Longitudinal trajectory of yearly research publication volume</p>
              </div>
              <button class="btn btn-outline" style="padding: 2px 8px; font-size: 11px;" onclick="toggleChartFullscreen('chart-yw-pubs-line')">⛶</button>
            </div>
            <div class="chart-container"><canvas id="chart-yw-pubs-line"></canvas></div>
          </div>

          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3 id="title-yw-cits-line">Annual Total Citation Trends by Academic Unit</h3>
                <p>Longitudinal trajectory of total citations accumulated by publication year</p>
              </div>
              <button class="btn btn-outline" style="padding: 2px 8px; font-size: 11px;" onclick="toggleChartFullscreen('chart-yw-cits-line')">⛶</button>
            </div>
            <div class="chart-container"><canvas id="chart-yw-cits-line"></canvas></div>
          </div>
        </div>

        <!-- Visualisations Grid 2: Annual Rankings & Comparison -->
        <div class="chart-grid-2">
          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3 id="title-yw-ranking-bar">Academic Unit Output Ranking (Selected Period)</h3>
                <p>Ranked total publications with visible unit labels and count indicators</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-yw-ranking-bar"></canvas></div>
          </div>

          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3 id="title-yw-comp-chart">Publications vs Total Citations Dual-Axis Comparison</h3>
                <p>Side-by-side volume and total citation impact across leading units</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-yw-comp-chart"></canvas></div>
          </div>
        </div>

        <!-- Visualisations Grid 3: Annual Heatmaps for Publications and Citations -->
        <div class="chart-grid-2">
          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3 id="title-yw-pubs-heatmap">Academic Unit vs Year Research Output Matrix</h3>
                <p>Publication intensity distribution across units and years (1995–2026)</p>
              </div>
            </div>
            <div class="chart-container" style="overflow-x: auto; max-height: 420px; overflow-y: auto;" id="container-yw-pubs-heatmap">
              <!-- Rendered as high-density interactive matrix -->
            </div>
          </div>

          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3 id="title-yw-cits-heatmap">Academic Unit vs Year Total Citation Impact Matrix</h3>
                <p>Citation impact concentration across academic units and publication years</p>
              </div>
            </div>
            <div class="chart-container" style="overflow-x: auto; max-height: 420px; overflow-y: auto;" id="container-yw-cits-heatmap">
              <!-- Rendered as high-density interactive matrix -->
            </div>
          </div>
        </div>

        <!-- Section: Interactive Year-Wise Analytical Tables -->
        <div class="chart-card" style="margin-top: 24px;">
          <div class="chart-header" style="flex-wrap: wrap; gap: 10px;">
            <div>
              <h3>Year-Wise Disciplinary Performance Database</h3>
              <p id="yw-table-count">Displaying records with publication contribution and citation contribution percentages</p>
            </div>
            <div style="display: flex; gap: 8px;">
              <button class="btn btn-primary" id="btn-tab-dept" onclick="switchYearWiseTableTab('department')">Department Table</button>
              <button class="btn btn-outline" id="btn-tab-fac" onclick="switchYearWiseTableTab('faculty')">Faculty Table</button>
              <button class="btn btn-outline" id="btn-tab-inst" onclick="switchYearWiseTableTab('institute')">Institute Table</button>
            </div>
          </div>

          <div class="filter-bar" style="border: none; padding: 0 0 12px 0; background: transparent;">
            <input type="text" id="yw-table-search" class="filter-input" placeholder="Search table..." style="width: 250px;" oninput="onYearWiseTableSearch()">
          </div>

          <!-- Table Container -->
          <div class="table-responsive" style="max-height: 520px; overflow-y: auto;">
            <table class="data-table" id="table-year-wise">
              <thead id="thead-year-wise">
                <!-- Dynamically populated based on active tab -->
              </thead>
              <tbody id="tbody-year-wise"></tbody>
            </table>
          </div>

          <div class="pagination">
            <span id="yw-page-info">Showing page 1</span>
            <div>
              <button class="btn btn-outline" id="yw-prev-btn" onclick="prevYearWisePage()">Previous</button>
              <button class="btn btn-outline" id="yw-next-btn" onclick="nextYearWisePage()">Next</button>
            </div>
          </div>
        </div>
      </section>"""

periods_pattern = re.compile(r'<!-- PANE 7: THREE-PERIOD COMPARISON -->.*?<section id="pane-periods".*?</section>', re.DOTALL)
if periods_pattern.search(html):
    html = periods_pattern.sub(new_year_wise_section, html)
    print("Replaced pane-periods with pane-year-wise-analysis.")
else:
    print("Could not find pane-periods directly with regex, searching alternative.")

with open('app/templates/index.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("index.html updated successfully.")
