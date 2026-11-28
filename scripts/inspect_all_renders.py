with open('app/static/js/dashboard.js', 'r', encoding='utf-8') as f:
    text = f.read()

funcs_to_check = [
    'renderKPIs',
    'renderAnnualCharts',
    'renderAnnualTable',
    'renderTopDepartmentsChart',
    'renderDepartmentRankingChart',
    'renderDepartmentTable',
    'renderInstitutes',
    'renderDocumentTypes',
    'renderCitationAnalysis',
    'loadCollaborationNetwork',
    'loadCollaborationPairs',
    'loadInternationalData',
    'loadIndianCollaborationData',
    'loadResearchers',
    'loadExplorerPublications',
    'loadSubjectsData',
    'loadDomainsData',
    'loadYearWiseModule'
]

for fn in funcs_to_check:
    pos = text.find(f'function {fn}(')
    if pos == -1:
        pos = text.find(f'function {fn} (')
    if pos == -1:
        pos = text.find(f'async function {fn}(')
    if pos == -1:
        pos = text.find(f'async function {fn} (')
    print(f"Function {fn}: {'FOUND at ' + str(pos) if pos != -1 else 'NOT FOUND!'}")
