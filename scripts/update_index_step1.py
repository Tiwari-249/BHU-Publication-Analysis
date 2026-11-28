# Script to generate the updated index.html with stabilized collaboration, complete subject areas, complete research domains, and modals

html_path = 'app/templates/index.html'
with open(html_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Let's inspect the exact lines to replace.
# 1. Update the sidebar to include Publications Explorer under Repository & Search
old_nav_end = '''      <div class="nav-item" data-pane="pane-top-pubs"><span class="nav-icon">🏆</span> <span>Top Publications</span></div>
    </div>'''

new_nav_end = '''      <div class="nav-item" data-pane="pane-top-pubs"><span class="nav-icon">🏆</span> <span>Top Publications</span></div>

      <div class="nav-category">Repository & Search</div>
      <div class="nav-item" data-pane="pane-explorer"><span class="nav-icon">🔍</span> <span>Publications Explorer</span></div>
    </div>'''

if old_nav_end in content:
    content = content.replace(old_nav_end, new_nav_end)
    print("Updated sidebar navigation.")
else:
    print("Sidebar navigation pattern not matched directly; will check.")

with open(html_path, 'w', encoding='utf-8') as f:
    f.write(content)
