with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines, 1):
    if 'id="pane-overview"' in l:
        print("Overview start line:", i)
    if 'id="pane-publications"' in l:
        print("Publications start line:", i)
    if 'id="pane-institutes"' in l:
        print("Institutes start line:", i)
    if 'id="pane-researchers"' in l:
        print("Researchers start line:", i)
    if 'id="pane-periods"' in l:
        print("Periods start line:", i)
    if 'id="pane-citations"' in l:
        print("Citations start line:", i)
