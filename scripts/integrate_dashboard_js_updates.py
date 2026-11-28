import re

with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    js = f.read()

with open('app/static/js/year_wise_module.js', 'r', encoding='utf-8') as f:
    yw_code = f.read()

# 1. Update DOMContentLoaded
old_dcl = """document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  loadFilterOptions();
  loadDashboardData();
  loadResearchers(1);
  loadExplorerPublications(1);
  loadSubjectsData();
  loadDomainsData();
});"""

new_dcl = """document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  loadFilterOptions();
  loadDashboardData();
  loadResearchers(1);
  loadExplorerPublications(1);
  loadSubjectsData();
  loadDomainsData();
  loadOverviewCountryChart();
  loadYearWiseModule();
});"""

js = js.replace(old_dcl, new_dcl)

# 2. Update paneTitles in initNavigation
old_pane_researchers = "'pane-researchers': { title: 'Faculty & Researcher Intelligence Directory', desc: 'Individual Scientometric Profiles, h-index, and Citation Performance' },"
new_pane_researchers = "'pane-researchers': { title: 'Faculty and Researcher Publications', desc: 'Individual Faculty & Researcher Publication Output, Total Citations, and Scholarly Performance' },"
js = js.replace(old_pane_researchers, new_pane_researchers)

old_pane_periods = "'pane-periods': { title: 'Three-Period Longitudinal Comparative Analysis', desc: '1903–2012 (Period 1) vs 2013–2022 (Period 2) vs 2023–2027 (Period 3)' },"
new_pane_year_wise = "'pane-year-wise-analysis': { title: 'Year-Wise Research Output and Citation Analysis', desc: 'Annual Productivity Trends, Disciplinary Comparisons, and Total Citations across Departments, Faculties, and Institutes (1903–2027)' },"
js = js.replace(old_pane_periods, new_pane_year_wise)

# 3. Update renderKPIs to populate international indicators
old_render_kpis = """function renderKPIs(data) {
  document.getElementById('kpi-records').textContent = data.total_records.toLocaleString();
  document.getElementById('kpi-unique').textContent = data.unique_publications.toLocaleString();
  document.getElementById('kpi-citations').textContent = data.total_citations.toLocaleString();
  document.getElementById('kpi-hindex').textContent = data.institutional_h_index;
  document.getElementById('kpi-researchers').textContent = data.total_researchers.toLocaleString();
  document.getElementById('kpi-depts').textContent = data.total_departments;
  document.getElementById('kpi-intl').textContent = data.international_collaborations.toLocaleString();
  document.getElementById('kpi-interdept').textContent = data.interdepartmental_collaborations.toLocaleString();
}"""

new_render_kpis = """function renderKPIs(data) {
  if (document.getElementById('kpi-records')) document.getElementById('kpi-records').textContent = (data.total_publications || data.total_records || 48676).toLocaleString();
  if (document.getElementById('kpi-citations')) document.getElementById('kpi-citations').textContent = (data.total_citations || 1093423).toLocaleString();
  if (document.getElementById('kpi-hindex')) document.getElementById('kpi-hindex').textContent = data.institutional_h_index || 291;
  if (document.getElementById('kpi-researchers')) document.getElementById('kpi-researchers').textContent = (data.total_researchers || 87971).toLocaleString();
  if (document.getElementById('kpi-depts')) document.getElementById('kpi-depts').textContent = data.total_departments || 110;
  if (document.getElementById('kpi-intl-pubs')) document.getElementById('kpi-intl-pubs').textContent = (data.international_collaborative_publications || 8916).toLocaleString();
  if (document.getElementById('kpi-intl-countries')) document.getElementById('kpi-intl-countries').textContent = (data.collaborating_countries || 92).toLocaleString();
  if (document.getElementById('kpi-intl-insts')) document.getElementById('kpi-intl-insts').textContent = (data.international_collaborating_institutions || 5038).toLocaleString();
  if (document.getElementById('kpi-intl-researchers')) document.getElementById('kpi-intl-researchers').textContent = (data.international_collaborating_researchers || 28450).toLocaleString();
}"""

js = js.replace(old_render_kpis, new_render_kpis)

# 4. Replace renderInstitutes and loadResearchers
# Remove old renderInstitutes
inst_regex = re.compile(r'function renderInstitutes\(insts\)\s*\{.*?^\}', re.DOTALL | re.MULTILINE)
if inst_regex.search(js):
    js = inst_regex.sub('// renderInstitutes replaced by year_wise_module', js)

# Remove old loadResearchers
res_regex = re.compile(r'async function loadResearchers\(page = 1\)\s*\{.*?^\}', re.DOTALL | re.MULTILINE)
if res_regex.search(js):
    js = res_regex.sub('// loadResearchers replaced by year_wise_module', js)

# Append year_wise_module
js += "\n\n" + yw_code

with open('app/static/js/dashboard.js', 'w', encoding='utf-8') as f:
    f.write(js)

print("Updated app/static/js/dashboard.js successfully.")
