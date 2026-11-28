import re

with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    js = f.read()

with open('app/static/js/enhancements.js', 'r', encoding='utf-8') as f:
    enhancements = f.read()

# 1. Update DOMContentLoaded
old_dcl = '''document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  loadFilterOptions();
  loadDashboardData();
  loadResearchers(1);
  loadExplorerPublications(1);
});'''

new_dcl = '''document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  loadFilterOptions();
  loadDashboardData();
  loadResearchers(1);
  loadExplorerPublications(1);
  loadSubjectsData();
  loadDomainsData();
});'''

js = js.replace(old_dcl, new_dcl)

# 2. Update paneTitles in initNavigation
old_pane_titles = """    'pane-collaboration': { title: 'Interdepartmental & Institutional Collaboration', desc: 'Interactive Centrality Network, Modularity Clusters, and Cross-Institute Synergy' },
    'pane-subjects': { title: 'Subject Area & Research Domains', desc: 'Distribution Across Physical, Life, Medical, Agricultural, and Social Sciences' },
    'pane-top-pubs': { title: 'Super-Impact Publication Repository', desc: 'Landmark Scholarly Contributions with over 500 Global Citations' },
    'pane-advanced': { title: 'Advanced Scientometrics & Lotka\\'s Law', desc: 'Author Productivity Modeling, Power Law Fitting, and Concentration Analysis' },
    'pane-topics': { title: 'Text Mining & LDA Topic Modeling', desc: '10 Unsupervised Computational Themes Across 45,001 Publication Abstracts' },
    'pane-explorer': { title: 'Master Publication Database Explorer', desc: 'Interactive Search, Multi-Filter Querying, and CSV Export of 48,676 Records' },
    'pane-methodology': { title: 'Scientometric Methodology & Audit Certification', desc: '48,677 Baseline Reconciliation, Preservation Audit, and Data Dictionary' }"""

new_pane_titles = """    'pane-collaboration': { title: 'Interdepartmental Research Collaboration Network', desc: 'Centrality Network, Modularity Clusters, and Cross-Institute Synergy across 110 BHU Departments' },
    'pane-subjects': { title: 'Scopus Subject Areas & Scientific Disciplines', desc: 'Comprehensive Scientometric Performance across 25 Standard Scopus ASJC Categories' },
    'pane-domains': { title: 'Core Research Domains & Emerging Themes', desc: 'High-Level Disciplinary Analytics across 7 Core Domains, Growth Velocities, and Computational Topics' },
    'pane-top-pubs': { title: 'Super-Impact Publication Repository', desc: 'Landmark Scholarly Contributions with over 500 Global Citations' },
    'pane-explorer': { title: 'Master Publication Database Explorer', desc: 'Interactive Search, Multi-Filter Querying, and CSV Export of 48,676 Records' }"""

js = js.replace(old_pane_titles, new_pane_titles)

# 3. Guard renderAdvancedScientometrics null checks
js = js.replace(
    "document.getElementById('kpi-lotka-n').textContent = lotka.exponent_n;",
    "if (document.getElementById('kpi-lotka-n')) document.getElementById('kpi-lotka-n').textContent = lotka.exponent_n;"
)
js = js.replace(
    "document.getElementById('kpi-lotka-r2').textContent = lotka.r2;",
    "if (document.getElementById('kpi-lotka-r2')) document.getElementById('kpi-lotka-r2').textContent = lotka.r2;"
)

# 4. Replace loadCollaborationNetwork and loadCollaborationPairs with enhancements
collab_pattern = re.compile(r'async function loadCollaborationNetwork\(\)\s*\{.*?async function loadCollaborationPairs\(\)\s*\{.*?^\}', re.DOTALL | re.MULTILINE)
if collab_pattern.search(js):
    js = collab_pattern.sub(enhancements, js)
    print("Replaced collaboration network and added subjects/domains/modals.")
else:
    print("Could not find collab_pattern, appending enhancements.")
    js += '\n\n' + enhancements

with open('app/static/js/dashboard.js', 'w', encoding='utf-8') as f:
    f.write(js)

print("dashboard.js updated successfully.")
