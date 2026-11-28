with open('app/templates/index.html', 'r', encoding='utf-8') as f:
    html = f.read()

new_modals = '''
  <!-- INTERDEPARTMENTAL COLLABORATION EDGE MODAL -->
  <div class="modal-overlay" id="modal-edge-collab">
    <div class="modal-content" style="max-width: 950px;">
      <div class="modal-header">
        <div>
          <h3 id="modal-edge-title">Department Collaboration Profile</h3>
          <p id="modal-edge-sub" style="color: var(--bhu-text-muted); font-size: 13px;">Joint research publications between BHU departments</p>
        </div>
        <button class="close-btn" onclick="closeEdgeModal()">&times;</button>
      </div>
      <div class="kpi-grid" style="margin-bottom: 16px;">
        <div class="kpi-card" style="padding: 10px;">
          <div class="kpi-label">Joint Publications</div>
          <div class="kpi-value" id="modal-edge-pubs" style="font-size: 20px;">-</div>
          <div class="kpi-sub">Co-authored Papers</div>
        </div>
        <div class="kpi-card blue" style="padding: 10px;">
          <div class="kpi-label">Total Citations</div>
          <div class="kpi-value" id="modal-edge-cits" style="font-size: 20px;">-</div>
          <div class="kpi-sub">Cumulative Impact</div>
        </div>
        <div class="kpi-card gold" style="padding: 10px;">
          <div class="kpi-label">Avg Citations</div>
          <div class="kpi-value" id="modal-edge-avg" style="font-size: 20px;">-</div>
          <div class="kpi-sub">Per Joint Paper</div>
        </div>
        <div class="kpi-card green" style="padding: 10px;">
          <div class="kpi-label">Collaboration Period</div>
          <div class="kpi-value" id="modal-edge-years" style="font-size: 18px;">-</div>
          <div class="kpi-sub">Recorded Years</div>
        </div>
      </div>
      <div class="table-responsive" style="max-height: 450px; overflow-y: auto;">
        <table class="data-table" id="modal-edge-pub-table">
          <thead>
            <tr>
              <th style="width: 55px;">Year</th>
              <th style="width: 65px;">Citations</th>
              <th>Publication Title</th>
              <th>Researchers (Full Names)</th>
              <th>Journal</th>
              <th style="width: 60px;">DOI</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
  </div>

  <!-- DISCIPLINARY DRILL-DOWN PUBLICATIONS MODAL (SUBJECTS & DOMAINS) -->
  <div class="modal-overlay" id="modal-drilldown-pubs">
    <div class="modal-content" style="max-width: 950px;">
      <div class="modal-header">
        <div>
          <h3 id="modal-drilldown-title">Disciplinary Publications Repository</h3>
          <p id="modal-drilldown-sub" style="color: var(--bhu-text-muted); font-size: 13px;">Publications catalogued under selected subject area or research domain</p>
        </div>
        <button class="close-btn" onclick="closeDrilldownModal()">&times;</button>
      </div>
      <div class="kpi-grid" style="margin-bottom: 16px;">
        <div class="kpi-card" style="padding: 10px;">
          <div class="kpi-label">Total Publications</div>
          <div class="kpi-value" id="modal-drilldown-count" style="font-size: 20px;">-</div>
          <div class="kpi-sub" id="modal-drilldown-scope">Total Disciplinary Output</div>
        </div>
        <div class="kpi-card blue" style="padding: 10px;">
          <div class="kpi-label">Displaying Top</div>
          <div class="kpi-value" style="font-size: 20px;">50</div>
          <div class="kpi-sub">Highest Cited Papers</div>
        </div>
      </div>
      <div class="table-responsive" style="max-height: 450px; overflow-y: auto;">
        <table class="data-table" id="modal-drilldown-table">
          <thead>
            <tr>
              <th style="width: 55px;">Year</th>
              <th style="width: 65px;">Citations</th>
              <th>Publication Title</th>
              <th>Researchers (Full Names)</th>
              <th>Journal</th>
              <th style="width: 60px;">DOI</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
  </div>
'''

if 'id="modal-edge-collab"' not in html:
    html = html.replace('  <script src="/static/js/dashboard.js"></script>', new_modals + '\n  <script src="/static/js/dashboard.js"></script>')
    with open('app/templates/index.html', 'w', encoding='utf-8') as f:
        f.write(html)
    print("Added new modals to index.html successfully.")
else:
    print("Modals already present in index.html.")
