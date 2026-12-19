
// ==========================================
// INTERDEPARTMENTAL COLLABORATION NETWORK CONTROLS & STABILIZATION
// ==========================================
let rawNetworkNodes = [];
let rawNetworkEdges = [];
let networkNodesDataSet = null;
let networkEdgesDataSet = null;

async function loadCollaborationNetwork() {
  try {
    const res = await fetch('/api/collaboration_network');
    const netData = await res.json();

    rawNetworkNodes = netData.nodes || [];
    rawNetworkEdges = netData.edges || [];

    document.getElementById('net-nodes').textContent = rawNetworkNodes.length;
    document.getElementById('net-edges').textContent = rawNetworkEdges.length.toLocaleString();

    const container = document.getElementById('network-container');
    if (!container || !window.vis) return;

    networkNodesDataSet = new vis.DataSet(rawNetworkNodes);
    networkEdgesDataSet = new vis.DataSet(rawNetworkEdges);

    const data = {
      nodes: networkNodesDataSet,
      edges: networkEdgesDataSet
    };

    const options = {
      nodes: {
        shape: 'dot',
        scaling: { min: 12, max: 46 },
        font: { size: 12, color: '#0f172a', face: 'system-ui, sans-serif' },
        borderWidth: 1.5,
        shadow: true
      },
      edges: {
<<<<<<< HEAD
        color: { color: '#cbd5e1', highlight: '#172B4D', hover: '#172B4D' },
=======
        color: { color: '#cbd5e1', highlight: '#800000', hover: '#800000' },
>>>>>>> origin/main
        smooth: { type: 'continuous' },
        scaling: { min: 1, max: 12 }
      },
      physics: {
        enabled: true,
        solver: 'barnesHut',
        barnesHut: {
          gravitationalConstant: -4000,
          centralGravity: 0.35,
          springLength: 95,
          springConstant: 0.04,
          damping: 0.09,
          avoidOverlap: 0.2
        },
        stabilization: {
          enabled: true,
          iterations: 120,
          updateInterval: 25
        }
      },
      interaction: {
        hover: true,
        tooltipDelay: 100,
        dragNodes: true,
        dragView: true,
        zoomView: true
      }
    };

    networkInstance = new vis.Network(container, data, options);

    // FREEZE PHYSICS ONCE EQUILIBRIUM IS REACHED
    networkInstance.once('stabilizationIterationsDone', function () {
      networkInstance.setOptions({ physics: { enabled: false } });
      console.log('Interdepartmental collaboration network stabilized and physics frozen.');
    });

    // Node selection interaction
    networkInstance.on('selectNode', function(params) {
      if (params.nodes && params.nodes.length > 0) {
        const selectedDept = params.nodes[0];
        showDepartmentCollaborationProfile(selectedDept);
        highlightNodeAndNeighbors(selectedDept);
      }
    });

    // Deselect interaction
    networkInstance.on('deselectNode', function() {
      resetNetworkHighlighting();
      resetDepartmentProfileBox();
    });

    // Edge selection interaction
    networkInstance.on('selectEdge', function(params) {
      if (params.edges && params.edges.length > 0 && (!params.nodes || params.nodes.length === 0)) {
        const edgeId = params.edges[0];
        const edge = networkEdgesDataSet.get(edgeId);
        if (edge) {
          openEdgeCollaborationModal(edge.from, edge.to);
        }
      }
    });

  } catch (err) {
    console.error('Error loading collaboration network:', err);
  }
}

async function showDepartmentCollaborationProfile(deptName) {
  const box = document.getElementById('dept-profile-box');
  if (!box) return;

  try {
    const res = await fetch(`/api/department_collaboration_profile/${encodeURIComponent(deptName)}`);
    const data = await res.json();
    if (data.error) {
      box.innerHTML = `<p style="color: #ef4444; font-size: 0.8125rem;">${data.error}</p>`;
      return;
    }

    let partnersHtml = '';
    if (data.collaborating_departments && data.collaborating_departments.length > 0) {
      data.collaborating_departments.slice(0, 10).forEach(p => {
        partnersHtml += `
          <div style="display: flex; justify-content: space-between; align-items: center; padding: 6px 0; border-bottom: 1px solid #f1f5f9; font-size: 0.75rem;">
            <span style="color: #334155; font-weight: 500;">${p.department}</span>
            <span class="badge badge-maroon" style="cursor: pointer;" onclick="openEdgeCollaborationModal('${deptName}', '${p.department}')">${p.joint_publications} pubs</span>
          </div>
        `;
      });
    } else {
      partnersHtml = '<p style="color: #94a3b8; font-size: 0.75rem;">No joint internal collaborations found.</p>';
    }

    box.innerHTML = `
      <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px;">
        <h4 style="font-size: 0.875rem; font-weight: 700; color: var(--bhu-navy); margin: 0;">${data.department}</h4>
        <button class="btn btn-outline" style="padding: 2px 6px; font-size: 0.625rem;" onclick="resetNetworkView()">Clear</button>
      </div>
      <div style="font-size: 0.6875rem; color: var(--bhu-text-muted); margin-bottom: 12px;">
        Institute: <strong style="color: #334155;">${data.institute}</strong>
      </div>
      <div class="kpi-grid" style="grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 14px;">
        <div class="kpi-card" style="padding: 8px;">
          <div class="kpi-label" style="font-size: 0.625rem;">Total Pubs</div>
          <div class="kpi-value" style="font-size: 1rem;">${data.total_publications.toLocaleString()}</div>
        </div>
        <div class="kpi-card gold" style="padding: 8px;">
          <div class="kpi-label" style="font-size: 0.625rem;">Partners</div>
          <div class="kpi-value" style="font-size: 1rem;">${data.collaborating_department_count}</div>
        </div>
      </div>
      <h5 style="font-size: 0.75rem; font-weight: 700; color: #475569; margin: 10px 0 6px 0;">Top Collaborating Departments:</h5>
      <div style="max-height: 280px; overflow-y: auto;">
        ${partnersHtml}
      </div>
    `;
  } catch (err) {
    console.error('Error fetching department profile:', err);
  }
}

function resetDepartmentProfileBox() {
  const box = document.getElementById('dept-profile-box');
  if (!box) return;
  box.innerHTML = `
    <div style="text-align: center; color: var(--bhu-text-muted); padding: 40px 10px;">
      <span style="font-size: 2rem; display: block; margin-bottom: 8px;">🕸️</span>
      <strong style="display: block; color: var(--bhu-navy); margin-bottom: 6px;">Department Profile</strong>
      <p style="font-size: 0.75rem; line-height: 1.4;">Click any department node in the network to inspect its collaboration partners and joint publication volumes.</p>
      <div style="margin-top: 20px; text-align: left; background: #f8fafc; padding: 12px; border-radius: 6px; font-size: 0.6875rem;">
        <strong style="color: var(--bhu-maroon); display: block; margin-bottom: 4px;">Interaction Tips:</strong>
        • <strong>Click Node:</strong> Highlight direct departmental links & load profile<br>
        • <strong>Click Edge:</strong> View joint publications & citations<br>
        • <strong>Drag Node:</strong> Reposition without jittering (physics locked)
      </div>
    </div>
  `;
}

function highlightNodeAndNeighbors(nodeId) {
  if (!networkNodesDataSet || !networkEdgesDataSet) return;
  const connectedEdges = rawNetworkEdges.filter(e => e.from === nodeId || e.to === nodeId);
  const connectedNodeIds = new Set([nodeId]);
  connectedEdges.forEach(e => { connectedNodeIds.add(e.from); connectedNodeIds.add(e.to); });

  networkNodesDataSet.forEach(node => {
    if (connectedNodeIds.has(node.id)) {
      networkNodesDataSet.update({ id: node.id, opacity: 1.0 });
    } else {
      networkNodesDataSet.update({ id: node.id, opacity: 0.15 });
    }
  });

  networkEdgesDataSet.forEach(edge => {
    if (edge.from === nodeId || edge.to === nodeId) {
<<<<<<< HEAD
      networkEdgesDataSet.update({ id: edge.id, color: { color: '#172B4D', opacity: 1.0 }, width: Math.max(2, (edge.value || 1) * 1.5) });
=======
      networkEdgesDataSet.update({ id: edge.id, color: { color: '#800000', opacity: 1.0 }, width: Math.max(2, (edge.value || 1) * 1.5) });
>>>>>>> origin/main
    } else {
      networkEdgesDataSet.update({ id: edge.id, color: { color: '#e2e8f0', opacity: 0.1 } });
    }
  });
}

function resetNetworkHighlighting() {
  if (!networkNodesDataSet || !networkEdgesDataSet) return;
  networkNodesDataSet.forEach(node => {
    networkNodesDataSet.update({ id: node.id, opacity: 1.0 });
  });
  networkEdgesDataSet.forEach(edge => {
    networkEdgesDataSet.update({ id: edge.id, color: { color: '#cbd5e1' }, width: edge.value || 1 });
  });
}

function searchNetworkDepartment() {
  const query = document.getElementById('net-search-input')?.value.trim().toLowerCase();
  if (!query || !networkInstance) return;
  const foundNode = rawNetworkNodes.find(n => n.id.toLowerCase().includes(query) || (n.label && n.label.toLowerCase().includes(query)));
  if (foundNode) {
    networkInstance.focus(foundNode.id, { scale: 1.2, animation: { duration: 500, easingFunction: 'easeInOutQuad' } });
    networkInstance.selectNodes([foundNode.id]);
    showDepartmentCollaborationProfile(foundNode.id);
    highlightNodeAndNeighbors(foundNode.id);
  }
}

function filterNetworkByInstitute() {
  applyNetworkFilters();
}

function filterNetworkByMinWeight() {
  applyNetworkFilters();
}

function applyNetworkFilters() {
  if (!networkNodesDataSet || !networkEdgesDataSet || !networkInstance) return;
  const inst = document.getElementById('net-inst-filter')?.value || '';
  const minWeight = parseInt(document.getElementById('net-min-weight')?.value || '1', 10);

  const filteredEdges = rawNetworkEdges.filter(e => (e.value || e.weight || 1) >= minWeight);
  const activeDeptSet = new Set();
  filteredEdges.forEach(e => { activeDeptSet.add(e.from); activeDeptSet.add(e.to); });

  const filteredNodes = rawNetworkNodes.filter(n => {
    const matchInst = !inst || n.institute === inst;
    const matchEdge = activeDeptSet.has(n.id);
    return matchInst && matchEdge;
  });

  networkNodesDataSet.clear();
  networkNodesDataSet.add(filteredNodes);

  const validNodeIds = new Set(filteredNodes.map(n => n.id));
  const validEdges = filteredEdges.filter(e => validNodeIds.has(e.from) && validNodeIds.has(e.to));

  networkEdgesDataSet.clear();
  networkEdgesDataSet.add(validEdges);

  document.getElementById('net-nodes').textContent = filteredNodes.length;
  document.getElementById('net-edges').textContent = validEdges.length.toLocaleString();

  networkInstance.fit();
}

function resetNetworkView() {
  const searchEl = document.getElementById('net-search-input');
  if (searchEl) searchEl.value = '';
  const instEl = document.getElementById('net-inst-filter');
  if (instEl) instEl.value = '';
  const minEl = document.getElementById('net-min-weight');
  if (minEl) minEl.value = 5;

  applyNetworkFilters();
  if (networkInstance) networkInstance.fit();
  resetDepartmentProfileBox();
  resetNetworkHighlighting();
}

function zoomNetwork(factor) {
  if (!networkInstance) return;
  const currentScale = networkInstance.getScale();
  networkInstance.moveTo({ scale: currentScale * factor, animation: { duration: 300 } });
}

function fitNetwork() {
  if (networkInstance) networkInstance.fit({ animation: { duration: 400 } });
}

function toggleNetworkFullscreen() {
  const card = document.getElementById('network-container');
  if (!card) return;
  if (!document.fullscreenElement) {
    if (card.requestFullscreen) card.requestFullscreen();
    else if (card.webkitRequestFullscreen) card.webkitRequestFullscreen();
  } else {
    if (document.exitFullscreen) document.exitFullscreen();
    else if (document.webkitExitFullscreen) document.webkitExitFullscreen();
  }
}

function exportNetworkImage() {
  if (!networkInstance) return;
  const canvas = document.querySelector('#network-container canvas');
  if (canvas) {
    const link = document.createElement('a');
    link.download = 'BHU_Interdepartmental_Collaboration_Network.png';
    link.href = canvas.toDataURL('image/png');
    link.click();
  }
}

async function openEdgeCollaborationModal(dept1, dept2) {
  try {
    const res = await fetch(`/api/collaboration_edge?dept1=${encodeURIComponent(dept1)}&dept2=${encodeURIComponent(dept2)}`);
    const data = await res.json();
    if (data.error) {
      alert(data.error);
      return;
    }

    document.getElementById('modal-edge-title').textContent = `${data.department_1} ⟷ ${data.department_2}`;
    document.getElementById('modal-edge-sub').textContent = `Cross-Departmental Collaboration Overview & Co-Authored Publications`;
    document.getElementById('modal-edge-pubs').textContent = data.joint_publications.toLocaleString();
    document.getElementById('modal-edge-cits').textContent = data.joint_citations.toLocaleString();
    document.getElementById('modal-edge-avg').textContent = data.average_citations;
    document.getElementById('modal-edge-years').textContent = data.years_range || '-';

    const tbody = document.querySelector('#modal-edge-pub-table tbody');
    if (tbody) {
      tbody.innerHTML = '';
      (data.publications || []).forEach(p => {
        const tr = document.createElement('tr');
        const doiLink = p.DOI ? `<a href="https://doi.org/${p.DOI}" target="_blank" style="color: #2563eb; text-decoration: underline;">DOI</a>` : '-';
        tr.innerHTML = `
          <td><strong>${p.Year}</strong></td>
          <td><span class="badge badge-maroon">${p.Citations.toLocaleString()}</span></td>
          <td><strong>${p.Title}</strong></td>
          <td style="max-width: 260px; font-size: 0.75rem;" title="${p.Authors || ''}">${p.Authors || '-'}</td>
          <td><em>${p.Journal || '-'}</em></td>
          <td>${doiLink}</td>
        `;
        tbody.appendChild(tr);
      });
    }

    const modal = document.getElementById('modal-edge-collab');
    if (modal) modal.style.display = 'flex';
  } catch (err) {
    console.error('Error opening edge collaboration modal:', err);
  }
}

function closeEdgeModal() {
  const modal = document.getElementById('modal-edge-collab');
  if (modal) modal.style.display = 'none';
}

async function loadCollaborationPairs() {
  try {
    const res = await fetch('/api/collaboration_pairs');
    const pairs = await res.json();
    const tbody = document.querySelector('#table-collab-pairs tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    pairs.forEach(p => {
      const tr = document.createElement('tr');
      const badgeClass = p.Cross_Institute_Collaboration === 'Yes' ? 'badge-gold' : 'badge-blue';
      tr.innerHTML = `
        <td><strong>${p.Department_1}</strong></td>
        <td><small>${p.Institute_1}</small></td>
        <td><strong>${p.Department_2}</strong></td>
        <td><small>${p.Institute_2}</small></td>
        <td><strong>${p.Joint_Publications.toLocaleString()}</strong></td>
        <td>${p.Joint_Citations.toLocaleString()}</td>
        <td><span class="badge ${badgeClass}">${p.Cross_Institute_Collaboration}</span></td>
        <td><button class="btn btn-outline" style="padding: 3px 8px; font-size: 0.6875rem;" onclick="openEdgeCollaborationModal('${p.Department_1.replace(/'/g, "\\'")}', '${p.Department_2.replace(/'/g, "\\'")}')">View Papers</button></td>
      `;
      tbody.appendChild(tr);
    });
  } catch (err) {
    console.error('Error loading pairs:', err);
  }
}

// ==========================================
// SCOPUS SUBJECT AREAS MODULE
// ==========================================
let allSubjectsData = [];
let allSubjectMatrix = [];

async function loadSubjectsData() {
  try {
    const res = await fetch('/api/subjects/summary');
    const data = await res.json();

    allSubjectsData = data.subjects || [];

    // KPIs
    if (data.summary) {
      document.getElementById('kpi-subj-total').textContent = data.summary.total_subject_areas;
      document.getElementById('kpi-subj-top').textContent = data.summary.top_subject;
      document.getElementById('kpi-subj-top-pubs').textContent = `${data.summary.top_subject_pubs.toLocaleString()} Publications`;
    }

    // Chart 1: Subject Area Ranking (Top 12)
    renderSubjectRankingChart(allSubjectsData.slice(0, 12));

    // Chart 2: Subject Area Citation Impact
    renderSubjectImpactChart(allSubjectsData.slice(0, 10));

    // Chart 3: Subject Area Annual Trends
    renderSubjectTrendsChart(allSubjectsData.slice(0, 6));

    // Matrix / Institute distribution
    const matrixRes = await fetch('/api/subjects/matrix');
    allSubjectMatrix = await matrixRes.json();
    renderSubjectMatrixChart(allSubjectMatrix);

    // Directory Table
    renderSubjectsTable(allSubjectsData);

  } catch (err) {
    console.error('Error loading subject areas:', err);
  }
}

function renderSubjectRankingChart(subjects) {
  const ctx = document.getElementById('chart-subject-ranking')?.getContext('2d');
  if (!ctx) return;
  if (charts['subject-ranking']) charts['subject-ranking'].destroy();

  const labels = subjects.map(s => s.subject_area.length > 28 ? s.subject_area.substring(0, 26) + '...' : s.subject_area);
  const data = subjects.map(s => s.publications);

  charts['subject-ranking'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Total Publications',
        data: data,
<<<<<<< HEAD
        backgroundColor: '#172B4D',
=======
        backgroundColor: '#800000',
>>>>>>> origin/main
        borderRadius: 4
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            title: (items) => subjects[items[0].dataIndex].subject_area,
            label: (item) => `Publications: ${item.raw.toLocaleString()} (${subjects[item.dataIndex].percentage_contribution}%)`
          }
        }
      },
      scales: {
        x: {
          beginAtZero: true,
          ticks: { callback: v => v.toLocaleString() },
          grace: '10%'
        }
      }
    },
    plugins: [countLabelsPlugin]
  });
}

function renderSubjectImpactChart(subjects) {
  const ctx = document.getElementById('chart-subject-impact')?.getContext('2d');
  if (!ctx) return;
  if (charts['subject-impact']) charts['subject-impact'].destroy();

  const labels = subjects.map(s => s.subject_area.length > 22 ? s.subject_area.substring(0, 20) + '...' : s.subject_area);
  const citations = subjects.map(s => s.citations);
  const avgCitations = subjects.map(s => s.average_citations);

  charts['subject-impact'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [
        {
          label: 'Total Citations',
          data: citations,
          backgroundColor: '#2563eb',
          yAxisID: 'y'
        },
        {
          label: 'Avg Citations / Pub',
          data: avgCitations,
          type: 'line',
          borderColor: '#d97706',
          backgroundColor: '#d97706',
          pointRadius: 4,
          yAxisID: 'y1'
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          type: 'linear',
          position: 'left',
          beginAtZero: true,
          ticks: { callback: v => v.toLocaleString() }
        },
        y1: {
          type: 'linear',
          position: 'right',
          beginAtZero: true,
          grid: { drawOnChartArea: false },
          ticks: { callback: v => v + ' cits/pub' }
        }
      }
    }
  });
}

function renderSubjectTrendsChart(topSubjects) {
  const ctx = document.getElementById('chart-subject-trends')?.getContext('2d');
  if (!ctx) return;
  if (charts['subject-trends']) charts['subject-trends'].destroy();

<<<<<<< HEAD
  const colors = ['#172B4D', '#2563eb', '#16a34a', '#d97706', '#9333ea', '#0891b2'];
=======
  const colors = ['#800000', '#2563eb', '#16a34a', '#d97706', '#9333ea', '#0891b2'];
>>>>>>> origin/main
  const years = Array.from({ length: 57 }, (_, i) => 1970 + i); // 1970 to 2026

  const datasets = topSubjects.map((s, idx) => {
    const trendMap = {};
    (s.annual_trend || []).forEach(t => { trendMap[t.year] = t.publications; });
    const dataPoints = years.map(y => trendMap[y] || 0);

    return {
      label: s.subject_area.length > 25 ? s.subject_area.substring(0, 23) + '...' : s.subject_area,
      data: dataPoints,
      borderColor: colors[idx % colors.length],
      backgroundColor: 'transparent',
      borderWidth: 2,
      pointRadius: 1,
      tension: 0.2
    };
  });

  charts['subject-trends'] = new Chart(ctx, {
    type: 'line',
    data: {
      labels: years,
      datasets: datasets
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 10 } } }
      },
      scales: {
        x: { ticks: { maxTicksLimit: 12 } },
        y: { beginAtZero: true }
      }
    }
  });
}

function renderSubjectMatrixChart(matrixData) {
  const ctx = document.getElementById('chart-subject-matrix')?.getContext('2d');
  if (!ctx || !matrixData || matrixData.length === 0) return;
  if (charts['subject-matrix']) charts['subject-matrix'].destroy();

  const topMatrix = matrixData.slice(0, 8);
  const labels = topMatrix.map(m => m.subject_area.length > 20 ? m.subject_area.substring(0, 18) + '...' : m.subject_area);

  // Group by primary institutes: Science, IMS, IAS, IIT/Eng, Others
  const sciData = topMatrix.map(m => m.institutes['Institute of Science'] || 0);
  const medData = topMatrix.map(m => m.institutes['Institute of Medical Sciences'] || 0);
  const agrData = topMatrix.map(m => m.institutes['Institute of Agricultural Sciences'] || 0);
  const engData = topMatrix.map(m => m.institutes['IIT (BHU) / Engineering & Technology'] || 0);

  charts['subject-matrix'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [
        { label: 'Science', data: sciData, backgroundColor: '#1e40af' },
        { label: 'Medical Sciences', data: medData, backgroundColor: '#dc2626' },
        { label: 'Agricultural Sciences', data: agrData, backgroundColor: '#16a34a' },
        { label: 'IIT / Engineering', data: engData, backgroundColor: '#d97706' }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { stacked: true },
        y: { stacked: true, beginAtZero: true }
      },
      plugins: {
        legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 11 } } }
      }
    }
  });
}

function renderSubjectsTable(subjects) {
  const tbody = document.querySelector('#table-subjects tbody');
  if (!tbody) return;
  tbody.innerHTML = '';

  subjects.forEach(s => {
    const topDept = (s.top_departments && s.top_departments.length > 0) ? s.top_departments[0].department : '-';
    const topInst = (s.top_institutes && s.top_institutes.length > 0) ? s.top_institutes[0].institute : '-';

    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${s.subject_area}</strong></td>
      <td><span class="badge badge-blue">${s.domain}</span></td>
      <td><strong>${s.publications.toLocaleString()}</strong></td>
      <td>${s.percentage_contribution}%</td>
      <td>${s.citations.toLocaleString()}</td>
      <td><strong>${s.average_citations}</strong></td>
      <td><small>${topDept}</small></td>
      <td><small>${topInst}</small></td>
      <td><button class="btn btn-outline" style="padding: 4px 8px; font-size: 0.6875rem;" onclick="openSubjectPublicationsModal('${s.subject_area.replace(/'/g, "\\'")}')">View Publications</button></td>
    `;
    tbody.appendChild(tr);
  });
}

function filterSubjectsTable() {
  const query = document.getElementById('subj-search')?.value.trim().toLowerCase() || '';
  const domain = document.getElementById('subj-domain-filter')?.value || '';
  const sort = document.getElementById('subj-sort')?.value || 'pubs_desc';

  let filtered = allSubjectsData.filter(s => {
    const matchQuery = !query || s.subject_area.toLowerCase().includes(query) || s.domain.toLowerCase().includes(query);
    const matchDomain = !domain || s.domain === domain;
    return matchQuery && matchDomain;
  });

  if (sort === 'pubs_desc') filtered.sort((a, b) => b.publications - a.publications);
  else if (sort === 'cits_desc') filtered.sort((a, b) => b.citations - a.citations);
  else if (sort === 'avg_desc') filtered.sort((a, b) => b.average_citations - a.average_citations);
  else if (sort === 'alpha') filtered.sort((a, b) => a.subject_area.localeCompare(b.subject_area));

  renderSubjectsTable(filtered);
  document.getElementById('subj-table-count').textContent = `Showing ${filtered.length} of ${allSubjectsData.length} Scopus Subject Areas.`;
}

function resetSubjectsFilter() {
  document.getElementById('subj-search').value = '';
  document.getElementById('subj-domain-filter').value = '';
  document.getElementById('subj-sort').value = 'pubs_desc';
  filterSubjectsTable();
}

// ==========================================
// RESEARCH DOMAINS & EMERGING THEMES MODULE
// ==========================================
let allDomainsData = [];
let allDomainThemes = { emerging_themes: [], declining_themes: [] };

async function loadDomainsData() {
  try {
    const [resSummary, resThemes] = await Promise.all([
      fetch('/api/domains/summary'),
      fetch('/api/domains/themes')
    ]);
    const summaryData = await resSummary.json();
    allDomainThemes = await resThemes.json();

    allDomainsData = summaryData.domains || [];

    // Chart 1: Domain Share Doughnut
    renderDomainShareChart(allDomainsData);

    // Chart 2: Domain Citation Impact
    renderDomainImpactChart(allDomainsData);

    // Chart 3: Emerging Themes Velocity
    renderEmergingThemesChart(allDomainThemes.emerging_themes.slice(0, 10));

    // Chart 4: Declining / Mature Themes
    renderDecliningThemesChart(allDomainThemes.declining_themes.slice(0, 8));

    // Keyword Explorer Dropdown
    populateDomainKeywordSelect(allDomainsData);

    // Directory Table
    renderDomainsTable(allDomainsData);

  } catch (err) {
    console.error('Error loading research domains:', err);
  }
}

function renderDomainShareChart(domains) {
  const ctx = document.getElementById('chart-domain-share')?.getContext('2d');
  if (!ctx) return;
  if (charts['domain-share']) charts['domain-share'].destroy();

  const labels = domains.map(d => d.domain);
  const data = domains.map(d => d.publications);
<<<<<<< HEAD
  const colors = ['#1e40af', '#172B4D', '#dc2626', '#d97706', '#16a34a', '#9333ea', '#0891b2', '#64748b'];
=======
  const colors = ['#1e40af', '#800000', '#dc2626', '#d97706', '#16a34a', '#9333ea', '#0891b2', '#64748b'];
>>>>>>> origin/main

  charts['domain-share'] = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: labels,
      datasets: [{
        data: data,
        backgroundColor: colors.slice(0, domains.length),
        borderWidth: 2,
        borderColor: '#ffffff'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'right', labels: { boxWidth: 12, font: { size: 11 } } },
        tooltip: {
          callbacks: {
            label: (item) => `${domains[item.dataIndex].domain}: ${item.raw.toLocaleString()} pubs (${domains[item.dataIndex].percentage_contribution}%)`
          }
        }
      }
    }
  });
}

function renderDomainImpactChart(domains) {
  const ctx = document.getElementById('chart-domain-impact')?.getContext('2d');
  if (!ctx) return;
  if (charts['domain-impact']) charts['domain-impact'].destroy();

  const labels = domains.map(d => d.domain.length > 20 ? d.domain.substring(0, 18) + '...' : d.domain);
  const citations = domains.map(d => d.citations);
  const avgCits = domains.map(d => d.average_citations);

  charts['domain-impact'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [
        {
          label: 'Total Citations',
          data: citations,
<<<<<<< HEAD
          backgroundColor: '#172B4D',
=======
          backgroundColor: '#800000',
>>>>>>> origin/main
          yAxisID: 'y'
        },
        {
          label: 'Avg Citations / Pub',
          data: avgCits,
          type: 'line',
          borderColor: '#2563eb',
          backgroundColor: '#2563eb',
          pointRadius: 5,
          yAxisID: 'y1'
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { type: 'linear', position: 'left', beginAtZero: true, ticks: { callback: v => v.toLocaleString() } },
        y1: { type: 'linear', position: 'right', beginAtZero: true, grid: { drawOnChartArea: false }, ticks: { callback: v => v + ' cits' } }
      }
    }
  });
}

function renderEmergingThemesChart(themes) {
  const ctx = document.getElementById('chart-emerging-themes')?.getContext('2d');
  if (!ctx || !themes || themes.length === 0) return;
  if (charts['emerging-themes']) charts['emerging-themes'].destroy();

  const labels = themes.map(t => t.theme);
  const velocities = themes.map(t => t.growth_pct);

  charts['emerging-themes'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Velocity Growth % (Period 3 vs Period 2)',
        data: velocities,
        backgroundColor: '#16a34a',
        borderRadius: 4
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (item) => `Velocity Growth: +${item.raw.toLocaleString()}% (P2: ${themes[item.dataIndex].frequency_p2} -> P3: ${themes[item.dataIndex].frequency_p3})`
          }
        }
      },
      scales: {
        x: { ticks: { callback: v => '+' + v + '%' } }
      }
    }
  });
}

function renderDecliningThemesChart(themes) {
  const ctx = document.getElementById('chart-declining-themes')?.getContext('2d');
  if (!ctx || !themes || themes.length === 0) return;
  if (charts['declining-themes']) charts['declining-themes'].destroy();

  const labels = themes.map(t => t.theme);
  const velocities = themes.map(t => t.growth_pct);

  charts['declining-themes'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Velocity Change % (Period 3 vs Period 2)',
        data: velocities,
        backgroundColor: '#64748b',
        borderRadius: 4
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (item) => `Velocity Shift: ${item.raw.toLocaleString()}% (P2: ${themes[item.dataIndex].frequency_p2} -> P3: ${themes[item.dataIndex].frequency_p3})`
          }
        }
      },
      scales: {
        x: { ticks: { callback: v => v + '%' } }
      }
    }
  });
}

function populateDomainKeywordSelect(domains) {
  const sel = document.getElementById('domain-keyword-select');
  if (!sel) return;
  sel.innerHTML = '';
  domains.forEach(d => {
    const opt = document.createElement('option');
    opt.value = d.domain;
    opt.textContent = d.domain;
    sel.appendChild(opt);
  });
  renderDomainKeywords();
}

function renderDomainKeywords() {
  const sel = document.getElementById('domain-keyword-select');
  const container = document.getElementById('domain-keywords-container');
  if (!sel || !container) return;

  const currentDomainName = sel.value;
  const domainObj = allDomainsData.find(d => d.domain === currentDomainName);
  if (!domainObj || !domainObj.top_keywords) {
    container.innerHTML = '<p style="color: #94a3b8; font-size: 0.75rem;">No keywords recorded.</p>';
    return;
  }

  container.innerHTML = '';
  domainObj.top_keywords.forEach(k => {
    const pill = document.createElement('span');
    pill.style.cssText = 'cursor: pointer; background: #e0f2fe; color: #0369a1; padding: 6px 12px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; display: inline-flex; align-items: center; gap: 6px; transition: transform 0.15s ease;';
    pill.innerHTML = `<span>${k.keyword}</span> <span style="background: #0284c7; color: #fff; border-radius: 10px; padding: 1px 6px; font-size: 0.625rem;">${k.count.toLocaleString()}</span>`;
    pill.onmouseover = () => { pill.style.transform = 'scale(1.05)'; };
    pill.onmouseout = () => { pill.style.transform = 'scale(1.0)'; };
    pill.onclick = () => searchPublicationsByKeyword(k.keyword);
    container.appendChild(pill);
  });
}

function renderDomainsTable(domains) {
  const tbody = document.querySelector('#table-domains tbody');
  if (!tbody) return;
  tbody.innerHTML = '';

  domains.forEach(d => {
    const topDept = (d.top_departments && d.top_departments.length > 0) ? d.top_departments[0].department : '-';
    const statusBadge = d.status === 'Emerging' ? '<span class="badge badge-green">Emerging</span>' : '<span class="badge badge-blue">Established</span>';
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${d.domain}</strong></td>
      <td><strong>${d.publications.toLocaleString()}</strong></td>
      <td>${d.percentage_contribution}%</td>
      <td>${d.citations.toLocaleString()}</td>
      <td><strong>${d.average_citations}</strong></td>
      <td>${d.annual_velocity_p2} &rarr; <strong>${d.annual_velocity_p3}</strong> / yr</td>
      <td><span style="color: ${d.growth_rate >= 0 ? '#16a34a' : '#ef4444'}; font-weight: 700;">${d.growth_rate >= 0 ? '+' : ''}${d.growth_rate}%</span></td>
      <td>${statusBadge}</td>
      <td><small>${topDept}</small></td>
      <td><button class="btn btn-outline" style="padding: 4px 8px; font-size: 0.6875rem;" onclick="openDomainPublicationsModal('${d.domain.replace(/'/g, "\\'")}')">View Publications</button></td>
    `;
    tbody.appendChild(tr);
  });
}

// ==========================================
// DISCIPLINARY DRILL-DOWN PUBLICATIONS MODAL
// ==========================================
async function openSubjectPublicationsModal(subjectArea) {
  try {
    const res = await fetch(`/api/subjects/publications?subject=${encodeURIComponent(subjectArea)}&limit=50`);
    const data = await res.json();

    document.getElementById('modal-drilldown-title').textContent = `Subject Area: ${data.subject}`;
    document.getElementById('modal-drilldown-sub').textContent = `Scopus ASJC Category • Top Cited Research Contributions`;
    document.getElementById('modal-drilldown-count').textContent = data.total.toLocaleString();
    document.getElementById('modal-drilldown-scope').textContent = `Total Papers in ${data.subject}`;

    populateDrilldownTable(data.publications);

    const modal = document.getElementById('modal-drilldown-pubs');
    if (modal) modal.style.display = 'flex';
  } catch (err) {
    console.error('Error opening subject publications modal:', err);
  }
}

async function openDomainPublicationsModal(domainName) {
  try {
    const res = await fetch(`/api/domains/publications?domain=${encodeURIComponent(domainName)}&limit=50`);
    const data = await res.json();

    document.getElementById('modal-drilldown-title').textContent = `Core Research Domain: ${data.domain}`;
    document.getElementById('modal-drilldown-sub').textContent = `Disciplinary Cluster • High-Impact Research Papers`;
    document.getElementById('modal-drilldown-count').textContent = data.total.toLocaleString();
    document.getElementById('modal-drilldown-scope').textContent = `Total Papers in ${data.domain}`;

    populateDrilldownTable(data.publications);

    const modal = document.getElementById('modal-drilldown-pubs');
    if (modal) modal.style.display = 'flex';
  } catch (err) {
    console.error('Error opening domain publications modal:', err);
  }
}

async function searchPublicationsByKeyword(keyword) {
  try {
    const res = await fetch(`/api/domains/publications?theme=${encodeURIComponent(keyword)}&limit=50`);
    const data = await res.json();

    document.getElementById('modal-drilldown-title').textContent = `Research Theme / Keyword: "${keyword}"`;
    document.getElementById('modal-drilldown-sub').textContent = `Scholarly Publications Indexed with "${keyword}"`;
    document.getElementById('modal-drilldown-count').textContent = data.total.toLocaleString();
    document.getElementById('modal-drilldown-scope').textContent = `Total Matching Papers`;

    populateDrilldownTable(data.publications);

    const modal = document.getElementById('modal-drilldown-pubs');
    if (modal) modal.style.display = 'flex';
  } catch (err) {
    console.error('Error searching publications by keyword:', err);
  }
}

function populateDrilldownTable(publications) {
  const tbody = document.querySelector('#modal-drilldown-table tbody');
  if (!tbody) return;
  tbody.innerHTML = '';

  (publications || []).forEach(p => {
    const tr = document.createElement('tr');
    const doiLink = p.DOI ? `<a href="https://doi.org/${p.DOI}" target="_blank" style="color: #2563eb; text-decoration: underline;">DOI</a>` : '-';
    tr.innerHTML = `
      <td><strong>${p.Year}</strong></td>
      <td><span class="badge badge-maroon">${p.Citations.toLocaleString()}</span></td>
      <td><strong>${p.Title}</strong></td>
      <td style="max-width: 260px; font-size: 0.75rem;" title="${p.Authors || ''}">${p.Authors || '-'}</td>
      <td><em>${p.Journal || '-'}</em></td>
      <td>${doiLink}</td>
    `;
    tbody.appendChild(tr);
  });
}

function closeDrilldownModal() {
  const modal = document.getElementById('modal-drilldown-pubs');
  if (modal) modal.style.display = 'none';
}
