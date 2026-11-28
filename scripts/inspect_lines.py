with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'id="pane-collaboration"' in l:
        print("pane-collaboration start:", i+1)
    if 'id="pane-subjects"' in l:
        print("pane-subjects start:", i+1)
    if 'id="pane-top-pubs"' in l:
        print("pane-top-pubs start:", i+1)
    if 'id="pane-advanced"' in l:
        print("pane-advanced start:", i+1)
    if 'id="pane-topics"' in l:
        print("pane-topics start:", i+1)
    if 'id="pane-explorer"' in l:
        print("pane-explorer start:", i+1)
    if 'id="pane-methodology"' in l:
        print("pane-methodology start:", i+1)
    if '</main>' in l:
        print("</main> line:", i+1)
