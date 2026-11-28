import re

with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Section 1: Enhanced pane-collaboration
new_collaboration = '''      <!-- PANE 9: COLLABORATION NETWORK -->
      <section id="pane-collaboration" class="tab-pane">
        <div class="kpi-grid">
          <div class="kpi-card">
            <div class="kpi-label">Collaborating Departments</div>
            <div class="kpi-value" id="net-nodes">110</div>
            <div class="kpi-sub">Network Nodes (BHU Depts)</div>
          </div>
          <div class="kpi-card gold">
            <div class="kpi-label">Collaboration Pairs</div>
            <div class="kpi-value" id="net-edges">1,405</div>
            <div class="kpi-sub">Interdepartmental Edges</div>
          </div>
          <div class="kpi-card blue">
            <div class="kpi-label">Joint Publications</div>
            <div class="kpi-value">7,973</div>
            <div class="kpi-sub">Co-Authored Publications</div>
          </div>
          <div class="kpi-card green">
            <div class="kpi-label">Network Modularity</div>
            <div class="kpi-value">0.2824</div>
            <div class="kpi-sub">6 Disciplinary Communities</div>
          </div>
        </div>

        <div class="chart-card" style="margin-bottom: 24px;">
          <div class="chart-header">
            <div>
              <h3>Stabilized Interdepartmental Research Collaboration Network</h3>
              <p>Nodes represent BHU academic departments; edges represent joint co-authored publications. Physics simulation automatically stabilizes to prevent jittering. Click any node for department profile or click any edge to inspect joint publications.</p>
            </div>
          </div>

          <!-- Network Control Toolbar -->
          <div class="network-toolbar" style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 14px; background: #f8fafc; padding: 10px 14px; border-radius: 8px; border: 1px solid var(--bhu-border);">
            <div style="display: flex; align-items: center; gap: 6px;">
              <label for="net-search-input" style="font-size: 12px; font-weight: 600; color: #475569;">Search Dept:</label>
              <input type="text" id="net-search-input" class="filter-input" placeholder="Type department..." style="width: 170px;" oninput="searchNetworkDepartment()">
            </div>
            <div style="display: flex; align-items: center; gap: 6px;">
              <label for="net-inst-filter" style="font-size: 12px; font-weight: 600; color: #475569;">Institute:</label>
              <select id="net-inst-filter" class="filter-select" style="width: 160px;" onchange="filterNetworkByInstitute()">
                <option value="">All Institutes</option>
                <option value="Institute of Science">Institute of Science</option>
                <option value="Institute of Medical Sciences">Institute of Medical Sciences</option>
                <option value="Institute of Agricultural Sciences">Institute of Agricultural Sciences</option>
                <option value="IIT (BHU) / Engineering & Technology">IIT (BHU) / Engineering</option>
                <option value="Faculty of Social Sciences">Faculty of Social Sciences</option>
                <option value="Faculty of Arts">Faculty of Arts</option>
                <option value="Faculty of Commerce">Faculty of Commerce</option>
              </select>
            </div>
            <div style="display: flex; align-items: center; gap: 6px;">
              <label for="net-min-weight" style="font-size: 12px; font-weight: 600; color: #475569;">Min Joint Pubs:</label>
              <input type="number" id="net-min-weight" class="filter-input" style="width: 70px;" min="1" value="5" onchange="filterNetworkByMinWeight()">
            </div>
            <button class="btn btn-outline" style="padding: 6px 12px; font-size: 12px;" onclick="resetNetworkView()">Reset</button>
            
            <div style="margin-left: auto; display: flex; gap: 6px; align-items: center;">
              <button class="btn btn-outline" style="padding: 6px 10px; font-size: 12px;" title="Zoom In" onclick="zoomNetwork(1.2)">🔍 +</button>
              <button class="btn btn-outline" style="padding: 6px 10px; font-size: 12px;" title="Zoom Out" onclick="zoomNetwork(0.8)">🔍 -</button>
              <button class="btn btn-outline" style="padding: 6px 10px; font-size: 12px;" title="Fit View" onclick="fitNetwork()">Fit</button>
              <button class="btn btn-outline" style="padding: 6px 10px; font-size: 12px;" title="Fullscreen" onclick="toggleNetworkFullscreen()">⛶ Fullscreen</button>
              <button class="btn btn-gold" style="padding: 6px 12px; font-size: 12px;" onclick="exportNetworkImage()">Export PNG</button>
            </div>
          </div>

          <!-- Network & Profile Grid -->
          <div style="display: grid; grid-template-columns: 3fr 1fr; gap: 16px;">
            <div id="network-container" style="height: 600px;"></div>
            
            <div id="dept-profile-box" style="background: #ffffff; border: 1px solid var(--bhu-border); border-radius: 8px; padding: 16px; overflow-y: auto; max-height: 600px;">
              <div style="text-align: center; color: var(--bhu-text-muted); padding: 40px 10px;">
                <span style="font-size: 32px; display: block; margin-bottom: 8px;">🕸️</span>
                <strong style="display: block; color: var(--bhu-navy); margin-bottom: 6px;">Department Profile</strong>
                <p style="font-size: 12px; line-height: 1.4;">Click any department node in the network to inspect its collaboration partners and joint publication volumes.</p>
                <div style="margin-top: 20px; text-align: left; background: #f8fafc; padding: 12px; border-radius: 6px; font-size: 11px;">
                  <strong style="color: var(--bhu-maroon); display: block; margin-bottom: 4px;">Interaction Tips:</strong>
                  • <strong>Click Node:</strong> Highlight direct departmental links & load profile<br>
                  • <strong>Click Edge:</strong> View joint publications & citations<br>
                  • <strong>Drag Node:</strong> Reposition without jittering (physics locked)
                </div>
              </div>
            </div>
          </div>

          <!-- Network Visual Legend -->
          <div style="display: flex; flex-wrap: wrap; gap: 16px; align-items: center; justify-content: center; margin-top: 14px; padding-top: 10px; border-top: 1px solid #f1f5f9; font-size: 11px;">
            <span style="font-weight: 700; color: #475569;">Institute Colors:</span>
            <span style="display: inline-flex; align-items: center; gap: 5px;"><span style="width: 10px; height: 10px; border-radius: 50%; background: #1e40af;"></span> Science</span>
            <span style="display: inline-flex; align-items: center; gap: 5px;"><span style="width: 10px; height: 10px; border-radius: 50%; background: #dc2626;"></span> Medical Sciences</span>
            <span style="display: inline-flex; align-items: center; gap: 5px;"><span style="width: 10px; height: 10px; border-radius: 50%; background: #16a34a;"></span> Agricultural Sciences</span>
            <span style="display: inline-flex; align-items: center; gap: 5px;"><span style="width: 10px; height: 10px; border-radius: 50%; background: #d97706;"></span> IIT (BHU) / Engineering</span>
            <span style="display: inline-flex; align-items: center; gap: 5px;"><span style="width: 10px; height: 10px; border-radius: 50%; background: #9333ea;"></span> Social Sciences & Arts</span>
            <span style="display: inline-flex; align-items: center; gap: 5px;"><span style="width: 10px; height: 10px; border-radius: 50%; background: #64748b;"></span> Central / Other</span>
            <span style="margin-left: 10px; color: #94a3b8;">|</span>
            <span style="color: #64748b;">Node size &propto; Total Output</span>
            <span style="color: #64748b;">Edge width &propto; Joint Publications</span>
          </div>
        </div>

        <div class="chart-card">
          <div class="chart-header">
            <div>
              <h3>Top 50 Collaborating Department Pairs</h3>
              <p>Frequency of joint publications, citations, and cross-institute partnerships. Click any pair to view collaborative publications.</p>
            </div>
          </div>
          <div class="table-responsive">
            <table class="data-table" id="table-collab-pairs">
              <thead>
                <tr>
                  <th>Department 1</th>
                  <th>Institute 1</th>
                  <th>Department 2</th>
                  <th>Institute 2</th>
                  <th>Joint Publications</th>
                  <th>Joint Citations</th>
                  <th>Cross-Institute?</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody></tbody>
            </table>
          </div>
        </div>
      </section>'''

# Section 2: Rebuilt pane-subjects (Scopus Subject Areas)
new_subjects = '''      <!-- PANE 10: SCOPUS SUBJECT AREAS -->
      <section id="pane-subjects" class="tab-pane">
        <div class="kpi-grid">
          <div class="kpi-card">
            <div class="kpi-label">Total Subject Areas</div>
            <div class="kpi-value" id="kpi-subj-total">25</div>
            <div class="kpi-sub">Standard Scopus ASJC Categories</div>
          </div>
          <div class="kpi-card gold">
            <div class="kpi-label">Top Subject by Output</div>
            <div class="kpi-value" style="font-size: 18px;" id="kpi-subj-top">Biochemistry & Genetics</div>
            <div class="kpi-sub" id="kpi-subj-top-pubs">11,561 Publications (23.8%)</div>
          </div>
          <div class="kpi-card blue">
            <div class="kpi-label">Highest Impact Subject</div>
            <div class="kpi-value" style="font-size: 18px;">Immunology & Microbiology</div>
            <div class="kpi-sub">33.45 Average Citations / Pub</div>
          </div>
          <div class="kpi-card green">
            <div class="kpi-label">Average Subject Citations</div>
            <div class="kpi-value">21.4</div>
            <div class="kpi-sub">Mean Citations Across All Subjects</div>
          </div>
        </div>

        <!-- Filter Bar -->
        <div class="filter-bar" style="border-radius: 8px; margin-bottom: 20px;">
          <div class="filter-group">
            <label for="subj-search">Search Subject:</label>
            <input type="text" id="subj-search" class="filter-input" placeholder="Filter subject name..." oninput="filterSubjectsTable()">
          </div>
          <div class="filter-group">
            <label for="subj-domain-filter">Domain:</label>
            <select id="subj-domain-filter" class="filter-select" onchange="filterSubjectsTable()">
              <option value="">All Domains</option>
              <option value="Biological, Agricultural & Life Sciences">Biological & Life Sciences</option>
              <option value="Physical, Chemical & Earth Sciences">Physical & Chemical Sciences</option>
              <option value="Medical, Health & Pharmaceutical Sciences">Medical & Health Sciences</option>
              <option value="Engineering, Technology & Computer Science">Engineering & Technology</option>
              <option value="Environmental & Agricultural Sciences">Environmental Sciences</option>
              <option value="Social Sciences, Humanities & Arts">Social Sciences & Humanities</option>
              <option value="Multidisciplinary & General Sciences">Multidisciplinary</option>
            </select>
          </div>
          <div class="filter-group">
            <label for="subj-sort">Sort By:</label>
            <select id="subj-sort" class="filter-select" onchange="filterSubjectsTable()">
              <option value="pubs_desc">Publications (High to Low)</option>
              <option value="cits_desc">Citations (High to Low)</option>
              <option value="avg_desc">Avg Citations (High to Low)</option>
              <option value="alpha">Alphabetical</option>
            </select>
          </div>
          <button class="btn btn-outline" onclick="resetSubjectsFilter()">Reset</button>
        </div>

        <!-- Charts Grid -->
        <div class="chart-grid-2">
          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Subject Area Output Ranking (Top 12)</h3>
                <p>Number of BHU research publications per Scopus scientific discipline</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-subject-ranking"></canvas></div>
          </div>

          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Subject Area Citation Impact</h3>
                <p>Total citations and average citations per publication across leading subjects</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-subject-impact"></canvas></div>
          </div>
        </div>

        <div class="chart-grid-2">
          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Subject Area Growth Trends (1950–2027)</h3>
                <p>Longitudinal evolution of scholarly volume across top 6 subject areas</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-subject-trends"></canvas></div>
          </div>

          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Subject Area vs Institute Distribution</h3>
                <p>Contribution share of BHU institutes across major scientific subjects</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-subject-matrix"></canvas></div>
          </div>
        </div>

        <!-- Interactive Directory Table -->
        <div class="chart-card" style="margin-top: 24px;">
          <div class="chart-header">
            <div>
              <h3>Scopus Subject Areas Directory (25 Disciplines)</h3>
              <p id="subj-table-count">Showing all 25 Scopus Subject Areas. Click "View Publications" for drill-down repository.</p>
            </div>
          </div>
          <div class="table-responsive">
            <table class="data-table" id="table-subjects">
              <thead>
                <tr>
                  <th>Subject Area</th>
                  <th>Core Research Domain</th>
                  <th>Total Publications</th>
                  <th>% Share</th>
                  <th>Total Citations</th>
                  <th>Avg Citations</th>
                  <th>Leading Department</th>
                  <th>Leading Institute</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody></tbody>
            </table>
          </div>
        </div>
      </section>'''

# Section 3: Rebuilt pane-domains (7 Core Research Domains & Emerging Themes)
new_domains = '''      <!-- PANE 11: RESEARCH DOMAINS & EMERGING THEMES -->
      <section id="pane-domains" class="tab-pane">
        <div class="kpi-grid">
          <div class="kpi-card">
            <div class="kpi-label">Core Research Domains</div>
            <div class="kpi-value" id="kpi-dom-total">7</div>
            <div class="kpi-sub">High-Level Disciplinary Clusters</div>
          </div>
          <div class="kpi-card gold">
            <div class="kpi-label">Top Domain by Volume</div>
            <div class="kpi-value" style="font-size: 18px;">Biological & Life Sciences</div>
            <div class="kpi-sub">13,598 Pubs (27.9% Share)</div>
          </div>
          <div class="kpi-card blue">
            <div class="kpi-label">Top Citations Domain</div>
            <div class="kpi-value" style="font-size: 18px;">Physical & Chemical Sciences</div>
            <div class="kpi-sub">362,810 Cumulative Citations</div>
          </div>
          <div class="kpi-card green">
            <div class="kpi-label">Fastest Emerging Theme</div>
            <div class="kpi-value" style="font-size: 18px;">Deep Learning / AI</div>
            <div class="kpi-sub">+830.0% Annual Velocity Growth</div>
          </div>
        </div>

        <div class="chart-grid-2">
          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Research Output Share by Core Domain</h3>
                <p>Distribution of BHU scholarly output across the 7 major scientific clusters</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-domain-share"></canvas></div>
          </div>

          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Domain Citation Impact Comparison</h3>
                <p>Total citations and average citations per paper across the 7 domains</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-domain-impact"></canvas></div>
          </div>
        </div>

        <div class="chart-grid-2">
          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Fastest Emerging Research Themes (Growth Velocity)</h3>
                <p>High-velocity computational & scientific themes with highest % growth (Period 3 vs Period 2)</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-emerging-themes"></canvas></div>
          </div>

          <div class="chart-card">
            <div class="chart-header">
              <div>
                <h3>Mature & Stabilizing Research Themes</h3>
                <p>Traditional research topics showing steady or slowing relative annual velocity</p>
              </div>
            </div>
            <div class="chart-container"><canvas id="chart-declining-themes"></canvas></div>
          </div>
        </div>

        <!-- Domain Keywords Explorer -->
        <div class="chart-card" style="margin-bottom: 24px;">
          <div class="chart-header">
            <div>
              <h3>Interactive Domain Keywords Explorer</h3>
              <p>Top 25 high-frequency authoritative terms per domain. Select a domain or click any term to explore research topics.</p>
            </div>
            <div>
              <select id="domain-keyword-select" class="filter-select" onchange="renderDomainKeywords()" style="font-weight: 600;">
                <!-- Populated dynamically -->
              </select>
            </div>
          </div>
          <div id="domain-keywords-container" style="display: flex; flex-wrap: wrap; gap: 8px; padding: 12px 6px;">
            <!-- Keyword badges populated dynamically -->
          </div>
        </div>

        <!-- Domains Directory Table -->
        <div class="chart-card">
          <div class="chart-header">
            <div>
              <h3>Core Research Domains Directory</h3>
              <p>Comprehensive scientometric performance and growth velocities across BHU's 7 research domains</p>
            </div>
          </div>
          <div class="table-responsive">
            <table class="data-table" id="table-domains">
              <thead>
                <tr>
                  <th>Core Research Domain</th>
                  <th>Total Publications</th>
                  <th>% Share</th>
                  <th>Total Citations</th>
                  <th>Avg Citations</th>
                  <th>Annual Velocity (P2 &rarr; P3)</th>
                  <th>Growth Rate</th>
                  <th>Status</th>
                  <th>Leading Department</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody></tbody>
            </table>
          </div>
        </div>
      </section>'''

# Combine the parts
# Replace from `<section id="pane-collaboration"` to before `<section id="pane-top-pubs"`
pattern_collab_and_subj = re.compile(r'<section id="pane-collaboration".*?(?=<section id="pane-top-pubs")', re.DOTALL)
if pattern_collab_and_subj.search(html):
    html = pattern_collab_and_subj.sub(new_collaboration + '\n\n' + new_subjects + '\n\n' + new_domains + '\n\n', html)
    print("Replaced collaboration and subjects, added domains.")
else:
    print("Could not match pattern_collab_and_subj.")

# Remove pane-advanced, pane-topics, pane-methodology, while keeping pane-explorer
# Let's inspect where pane-advanced starts and where pane-explorer starts
pattern_advanced_topics = re.compile(r'<!-- PANE 12: ADVANCED SCIENTOMETRICS.*?<!-- PANE 14: DATA EXPLORER -->', re.DOTALL)
if pattern_advanced_topics.search(html):
    html = pattern_advanced_topics.sub('<!-- PANE 14: DATA EXPLORER -->\n      ', html)
    print("Removed pane-advanced and pane-topics.")
else:
    print("Could not match pattern_advanced_topics.")

pattern_methodology = re.compile(r'<!-- PANE 15: METHODOLOGY & AUDIT.*?</section>\s*(?=</main>)', re.DOTALL)
if pattern_methodology.search(html):
    html = pattern_methodology.sub('', html)
    print("Removed pane-methodology.")
else:
    print("Could not match pattern_methodology.")

with open('app/templates/index.html', 'w', encoding='utf-8') as f:
    f.write(html)
