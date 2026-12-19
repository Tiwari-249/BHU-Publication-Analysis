
// ==========================================
// INSTITUTIONAL OVERVIEW COUNTRY CHART
// ==========================================
let allOverviewCountries = [];

async function loadOverviewCountryChart() {
  try {
    const res = await fetch('/api/international/countries');
    allOverviewCountries = await res.json();
    renderOverviewCountryChart(10);
  } catch (err) {
    console.error('Error loading overview countries:', err);
  }
}

function renderOverviewCountryChart(limit = 10) {
  const ctx = document.getElementById('chart-overview-countries')?.getContext('2d');
  if (!ctx || !allOverviewCountries || allOverviewCountries.length === 0) return;
  if (charts['overview-countries']) charts['overview-countries'].destroy();

  const subset = allOverviewCountries.slice(0, limit);
  const labels = subset.map(c => c.country);
  const data = subset.map(c => c.collaborative_publications || c.publications || 0);

  charts['overview-countries'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Collaborative Publications',
        data: data,
        backgroundColor: '#172B4D',
        borderRadius: 4
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      layout: { padding: { right: 80 } },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            title: (items) => subset[items[0].dataIndex].country,
            label: (item) => {
              const c = subset[item.dataIndex];
              const pubs = c.collaborative_publications || c.publications || 0;
              const pct = c.percentage_contribution || c.percentage || 0;
              const cits = c.total_citations || c.citations || 0;
              const avg = c.average_citations || 0;
              const insts = c.distinct_institutions || 0;
              return [
                `Collaborative Publications: ${pubs.toLocaleString()} (${pct}%)`,
                `Total Citations: ${cits.toLocaleString()}`,
                `Average Citations: ${avg} / pub`,
                `Collaborating Institutions: ${insts}`
              ];
            }
          }
        }
      },
      scales: {
        x: {
          beginAtZero: true,
          ticks: { callback: v => v.toLocaleString() },
          grace: '15%'
        }
      },
      onClick: (e, elements) => {
        if (elements.length > 0) {
          const idx = elements[0].index;
          const countryName = subset[idx].country;
          navigateToPane('pane-international');
          setTimeout(() => {
            const searchInput = document.getElementById('country-search');
            if (searchInput) {
              searchInput.value = countryName;
              filterCountryTable();
            }
          }, 300);
        }
      }
    },
    plugins: [countLabelsPlugin]
  });
}

function navigateToPane(paneId) {
  const navItem = document.querySelector(`.nav-item[data-pane="${paneId}"]`);
  if (navItem) navItem.click();
}

function toggleChartFullscreen(canvasId) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  const card = canvas.closest('.chart-card') || canvas;
  if (!document.fullscreenElement) {
    if (card.requestFullscreen) card.requestFullscreen();
    else if (card.webkitRequestFullscreen) card.webkitRequestFullscreen();
  } else {
    if (document.exitFullscreen) document.exitFullscreen();
    else if (document.webkitExitFullscreen) document.webkitExitFullscreen();
  }
}

// ==========================================
// FIXED INSTITUTE CITATIONS & PUBLICATIONS
// ==========================================
function renderInstitutes(insts) {
  const tbody = document.querySelector('#table-institutes tbody');
  if (tbody) {
    tbody.innerHTML = '';
    insts.forEach(i => {
      const pubs = i.Total_Publications || i.publication_participations || 0;
      const cits = i.Total_Citations !== undefined ? i.Total_Citations : (i.total_citations || 0);
      const avgCits = i.Avg_Citations || i.avg_citations || (pubs ? (cits / pubs).toFixed(2) : 0);
      const hi100 = i.Highly_Cited_100 || i.highly_cited_100 || 0;
      const intlPubs = i.International_Pubs || i.international_pubs || 0;
      const pctPubs = i.Percentage_of_BHU_Pubs || i.percentage_of_bhu_pubs || 0;
      const pctCits = i.Percentage_of_BHU_Cits || i.percentage_of_bhu_cits || 0;

      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td><strong>${i.Institute}</strong></td>
        <td><strong>${pubs.toLocaleString()}</strong></td>
        <td><strong style="color: #172B4D;">${cits.toLocaleString()}</strong></td>
        <td>${avgCits}</td>
        <td><span class="badge badge-maroon">${hi100.toLocaleString()}</span></td>
        <td>${intlPubs.toLocaleString()}</td>
        <td>${pctPubs}%</td>
        <td>${pctCits}%</td>
        <td><button class="btn btn-outline" style="padding: 2px 8px; font-size: 0.6875rem;" onclick="viewInstituteDetails('${i.Institute.replace(/'/g, "\\'")}')">Details</button></td>
      `;
      tbody.appendChild(tr);
    });
  }

  // 1. Institute Publications Bar Chart
  const ctxPubs = document.getElementById('chart-inst-pubs')?.getContext('2d');
  if (ctxPubs && window.Chart) {
    if (charts['inst-pubs']) charts['inst-pubs'].destroy();
    const sortedByPubs = [...insts].sort((a, b) => (b.Total_Publications || b.publication_participations || 0) - (a.Total_Publications || a.publication_participations || 0)).slice(0, 10);
    charts['inst-pubs'] = new Chart(ctxPubs, {
      type: 'bar',
      data: {
        labels: sortedByPubs.map(i => i.Institute.replace('Institute of ', '').replace('Faculty of ', '')),
        datasets: [{
          label: 'Total Publications',
          data: sortedByPubs.map(i => i.Total_Publications || i.publication_participations || 0),
          backgroundColor: '#2563eb',
          borderRadius: 4
        }]
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        layout: { padding: { right: 85 } },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              title: (items) => sortedByPubs[items[0].dataIndex].Institute,
              label: (item) => `Total Publications: ${item.raw.toLocaleString()}`
            }
          }
        },
        scales: {
          x: { beginAtZero: true, grace: '15%' }
        }
      },
      plugins: [countLabelsPlugin]
    });
  }

  // 2. Fixed Institute Total Citations Bar Chart (Ranked Highest to Lowest by Total Citations)
  const ctxCits = document.getElementById('chart-inst-cits')?.getContext('2d');
  if (ctxCits && window.Chart) {
    if (charts['inst-cits']) charts['inst-cits'].destroy();
    const sortedByCits = [...insts].sort((a, b) => {
      const c1 = b.Total_Citations !== undefined ? b.Total_Citations : (b.total_citations || 0);
      const c2 = a.Total_Citations !== undefined ? a.Total_Citations : (a.total_citations || 0);
      return c1 - c2;
    }).slice(0, 10);

    const labels = sortedByCits.map(i => i.Institute.replace('Institute of ', '').replace('Faculty of ', ''));
    const data = sortedByCits.map(i => i.Total_Citations !== undefined ? i.Total_Citations : (i.total_citations || 0));

    charts['inst-cits'] = new Chart(ctxCits, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [{
          label: 'Total Citations',
          data: data,
          backgroundColor: '#172B4D',
          borderRadius: 4
        }]
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        layout: { padding: { right: 90 } },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              title: (items) => sortedByCits[items[0].dataIndex].Institute,
              label: (item) => {
                const inst = sortedByCits[item.dataIndex];
                const pubs = inst.Total_Publications || inst.publication_participations || 0;
                return [
                  `Total Citations: ${item.raw.toLocaleString()}`,
                  `Total Publications: ${pubs.toLocaleString()}`,
                  `Average Citations: ${(item.raw / (pubs || 1)).toFixed(2)} / pub`
                ];
              }
            }
          }
        },
        scales: {
          x: {
            beginAtZero: true,
            ticks: { callback: v => v.toLocaleString() },
            grace: '18%'
          }
        },
        onClick: (e, elements) => {
          if (elements.length > 0) {
            const idx = elements[0].index;
            viewInstituteDetails(sortedByCits[idx].Institute);
          }
        }
      },
      plugins: [{
        id: 'citationCountLabelsPlugin',
        afterDatasetsDraw(chart) {
          const { ctx } = chart;
          ctx.save();
          chart.data.datasets.forEach((dataset, i) => {
            const meta = chart.getDatasetMeta(i);
            meta.data.forEach((bar, index) => {
              const val = dataset.data[index];
              if (val !== null && val !== undefined) {
                const formatted = Number(val).toLocaleString() + ' cits';
                ctx.font = 'bold 11px system-ui, sans-serif';
                ctx.fillStyle = '#c58e0eff';
                ctx.textAlign = 'left';
                ctx.textBaseline = 'middle';
                ctx.fillText(formatted, bar.x + 8, bar.y);
              }
            });
          });
          ctx.restore();
        }
      }]
    });
  }
}

function viewInstituteDetails(instName) {
  // Filter department analytics by institute
  const deptInstSelect = document.getElementById('dept-inst-filter');
  if (deptInstSelect) {
    deptInstSelect.value = instName;
    navigateToPane('pane-departments');
    setTimeout(() => filterDepartments(), 250);
  }
}

// ==========================================
// UPDATED RESEARCHER PUBLICATIONS DIRECTORY
// ==========================================
async function loadResearchers(page = 1) {
  currentResearcherPage = page;
  const search = document.getElementById('res-search')?.value || '';
  const dept = document.getElementById('res-dept-filter')?.value || '';
  const sortBy = document.getElementById('res-sort')?.value || 'publications';

  try {
    const res = await fetch(`/api/researchers?page=${page}&limit=20&search=${encodeURIComponent(search)}&department=${encodeURIComponent(dept)}&sort_by=${sortBy}`);
    const data = await res.json();

    const tbody = document.querySelector('#table-researchers tbody');
    if (!tbody) return;
    tbody.innerHTML = '';

    data.researchers.forEach(r => {
      const fullName = r.Formatted_Full_Name || r.Author_Full_Name || r.Author_Name;
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td><strong>${fullName}</strong></td>
        <td><code>${r.Author_ID}</code></td>
        <td>${r.Primary_Department}</td>
        <td><small>${r.Primary_Institute}</small></td>
        <td><strong>${r.Total_Publications.toLocaleString()}</strong></td>
        <td><strong style="color: #172B4D;">${r.Total_Citations.toLocaleString()}</strong></td>
        <td><span class="badge badge-maroon">${r.H_Index}</span></td>
        <td><button class="btn btn-outline" style="padding: 3px 8px; font-size: 0.6875rem;" onclick="viewResearcherModal('${r.Author_ID}')">Profile</button></td>
      `;
      tbody.appendChild(tr);
    });

    const totalPages = Math.ceil(data.total / data.limit) || 1;
    const pageInfo = document.getElementById('res-page-info');
    if (pageInfo) pageInfo.textContent = `Showing page ${page} of ${totalPages.toLocaleString()} (${data.total.toLocaleString()} total profiles)`;
    const prevBtn = document.getElementById('res-prev-btn');
    if (prevBtn) prevBtn.disabled = (page <= 1);
    const nextBtn = document.getElementById('res-next-btn');
    if (nextBtn) nextBtn.disabled = (page >= totalPages);
  } catch (err) {
    console.error('Error loading researchers:', err);
  }
}

// ==========================================
// YEAR-WISE RESEARCH OUTPUT & CITATION ANALYSIS
// ==========================================
let yearWiseSummary = null;
let activeYearWiseTab = 'department';
let currentYearWisePage = 1;
let yearWiseEntities = { department: [], faculty: [], institute: [] };
let selectedYearWiseEntity = '';

async function loadYearWiseModule() {
  try {
    const [summaryRes, entitiesRes] = await Promise.all([
      fetch('/api/year_wise/summary'),
      fetch('/api/year_wise/entities')
    ]);
    yearWiseSummary = await summaryRes.json();
    yearWiseEntities = await entitiesRes.json();

    populateYearWiseControls();
    applyYearWiseFilters();
    loadYearWiseTable(1);
    populateYearWiseEntityDropdown('department');
  } catch (err) {
    console.error('Error loading year-wise summary:', err);
  }
}

function populateYearWiseControls() {
  if (!yearWiseSummary) return;

  // Populate Single Year Dropdown (1990–2026)
  const yearSelect = document.getElementById('yw-year-select');
  if (yearSelect) {
    yearSelect.innerHTML = '<option value="">All Years (1990–2026)</option>';
    const yearsInRange = (yearWiseSummary.years || [])
      .map(y => Number(y))
      .filter(y => Number.isFinite(y) && y >= 1990 && y <= 2026)
      .sort((a, b) => b - a);
    const reversedYears = yearsInRange.length
      ? yearsInRange
      : Array.from({ length: 2026 - 1990 + 1 }, (_, i) => 2026 - i);
    reversedYears.forEach(y => {
      const opt = document.createElement('option');
      opt.value = y;
      opt.textContent = `Year ${y}`;
      yearSelect.appendChild(opt);
    });
  }

  // Populate Units for Level
  populateYearWiseUnits();
}

function onYearWiseLevelChange() {
  populateYearWiseUnits();
  applyYearWiseFilters();
  switchYearWiseTableTab(document.getElementById('yw-level-select')?.value || 'department');
}

function populateYearWiseUnits() {
  if (!yearWiseSummary) return;
  const level = document.getElementById('yw-level-select')?.value || 'department';
  const unitSelect = document.getElementById('yw-unit-select');
  if (!unitSelect) return;

  unitSelect.innerHTML = '<option value="">All Top Academic Units</option>';
  let list = [];
  if (level === 'faculty') list = yearWiseSummary.top_faculties || [];
  else if (level === 'institute') list = (yearWiseSummary.top_institutes || []).slice(0, 15);
  else list = yearWiseSummary.top_departments || [];

  list.forEach(u => {
    const opt = document.createElement('option');
    opt.value = u;
    opt.textContent = u;
    unitSelect.appendChild(opt);
  });
}

async function applyYearWiseFilters() {
  if (!yearWiseSummary) return;

  const level = document.getElementById('yw-level-select')?.value || 'department';
  const singleYear = document.getElementById('yw-year-select')?.value;
  const startYear = parseInt(document.getElementById('yw-start-year')?.value || '1990', 10);
  const endYear = parseInt(document.getElementById('yw-end-year')?.value || '2026', 10);
  const selectedUnit = document.getElementById('yw-unit-select')?.value;
  const metric = document.getElementById('yw-metric-select')?.value || 'both';

  // Titles update
  const levelName = level.charAt(0).toUpperCase() + level.slice(1);
  const titlePubs = document.getElementById('title-yw-pubs-line');
  if (titlePubs) titlePubs.textContent = `Annual Research Output Trends (${levelName} Level)`;
  const titleCits = document.getElementById('title-yw-cits-line');
  if (titleCits) titleCits.textContent = `Annual Total Citation Trends (${levelName} Level)`;
  const titleRank = document.getElementById('title-yw-ranking-bar');
  if (titleRank) titleRank.textContent = singleYear ? `Academic Unit Ranking in Year ${singleYear}` : `Top Performing Academic Units (${startYear}–${endYear})`;

  // 1. Fetch Comparison Time Series
  let unitsToFetch = [];
  if (selectedUnit) {
    unitsToFetch = [selectedUnit];
  } else {
    if (level === 'faculty') unitsToFetch = (yearWiseSummary.top_faculties || []).slice(0, 6);
    else if (level === 'institute') unitsToFetch = (yearWiseSummary.top_institutes || []).slice(0, 6);
    else unitsToFetch = (yearWiseSummary.top_departments || []).slice(0, 6);
  }

  const queryParams = new URLSearchParams();
  queryParams.set('level', level);
  queryParams.set('start_year', startYear);
  queryParams.set('end_year', endYear);
  unitsToFetch.forEach(u => queryParams.append('units', u));

  try {
    const compRes = await fetch(`/api/year_wise/compare?${queryParams.toString()}`);
    const compData = await compRes.json();
    renderYearWiseLineCharts(compData, unitsToFetch, startYear, endYear, metric);
  } catch (err) {
    console.error('Error fetching year-wise comparison data:', err);
  }

  // 2. Render Heatmaps
  renderYearWiseHeatmaps(level);

  // 3. Render Ranking & Dual Axis Charts
  renderYearWiseRankingAndComparison(level, singleYear, startYear, endYear);

  // 4. Reload Active Table
  loadYearWiseTable(1);
}

function renderYearWiseLineCharts(compData, units, startYear, endYear, metric) {
  const years = [];
  for (let y = startYear; y <= endYear; y++) years.push(y);

  const colors = ['#172B4D', '#2563eb', '#16a34a', '#d97706', '#9333ea', '#0891b2', '#e11d48', '#4f46e5'];

  // A. Publications Line Chart
  const ctxPubs = document.getElementById('chart-yw-pubs-line')?.getContext('2d');
  if (ctxPubs && window.Chart) {
    if (charts['yw-pubs-line']) charts['yw-pubs-line'].destroy();

    const pubDatasets = units.map((unit, idx) => {
      const unitRecords = compData.filter(d => d.Unit === unit);
      const yearMap = {};
      unitRecords.forEach(r => { yearMap[r.Year] = r.Total_Publications; });
      return {
        label: unit.length > 25 ? unit.substring(0, 23) + '...' : unit,
        data: years.map(y => yearMap[y] || 0),
        borderColor: colors[idx % colors.length],
        backgroundColor: 'transparent',
        borderWidth: 2,
        tension: 0.2,
        pointRadius: 2
      };
    });

    charts['yw-pubs-line'] = new Chart(ctxPubs, {
      type: 'line',
      data: { labels: years, datasets: pubDatasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 10 } } }
        },
        scales: {
          x: { ticks: { maxTicksLimit: 12 } },
          y: { beginAtZero: true, title: { display: true, text: 'Publications' } }
        }
      }
    });
  }

  // B. Citations Line Chart
  const ctxCits = document.getElementById('chart-yw-cits-line')?.getContext('2d');
  if (ctxCits && window.Chart) {
    if (charts['yw-cits-line']) charts['yw-cits-line'].destroy();

    const citDatasets = units.map((unit, idx) => {
      const unitRecords = compData.filter(d => d.Unit === unit);
      const yearMap = {};
      unitRecords.forEach(r => { yearMap[r.Year] = r.Total_Citations; });
      return {
        label: unit.length > 25 ? unit.substring(0, 23) + '...' : unit,
        data: years.map(y => yearMap[y] || 0),
        borderColor: colors[idx % colors.length],
        backgroundColor: 'transparent',
        borderWidth: 2,
        tension: 0.2,
        pointRadius: 2
      };
    });

    charts['yw-cits-line'] = new Chart(ctxCits, {
      type: 'line',
      data: { labels: years, datasets: citDatasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 10 } } }
        },
        scales: {
          x: { ticks: { maxTicksLimit: 12 } },
          y: { beginAtZero: true, title: { display: true, text: 'Total Citations' } }
        }
      }
    });
  }
}

function renderYearWiseHeatmaps(level) {
  if (!yearWiseSummary) return;
  if (!document.getElementById('container-yw-pubs-heatmap') && !document.getElementById('container-yw-cits-heatmap')) return;

  const years = yearWiseSummary.heatmap_years || [];
  let pubsMatrix = [];
  let citsMatrix = [];

  if (level === 'faculty') {
    pubsMatrix = yearWiseSummary.faculty_heatmap_pubs || [];
    citsMatrix = yearWiseSummary.faculty_heatmap_cits || [];
  } else if (level === 'institute') {
    pubsMatrix = yearWiseSummary.institute_heatmap_pubs || [];
    citsMatrix = yearWiseSummary.institute_heatmap_cits || [];
  } else {
    pubsMatrix = (yearWiseSummary.department_heatmap_pubs || []).slice(0, 10);
    citsMatrix = (yearWiseSummary.department_heatmap_cits || []).slice(0, 10);
  }

  // Helper to build HTML table matrix with color shading
  function buildMatrixHtml(matrixData, isCitations) {
    if (!matrixData || matrixData.length === 0) return '<p style="padding: 10px;">No data</p>';

    // Find max value for color scale
    let maxVal = 1;
    matrixData.forEach(row => {
      row.values.forEach(v => { if (v > maxVal) maxVal = v; });
    });

    let ths = '<th style="position: sticky; left: 0; background: #f8fafc; z-index: 2;">Academic Unit</th>';
    years.forEach(y => { ths += `<th style="padding: 4px 6px; font-size: 0.625rem;">'${String(y).slice(2)}</th>`; });

    let trs = '';
    matrixData.forEach(row => {
      const unitName = row.department || row.faculty || row.institute;
      let tds = `<td style="position: sticky; left: 0; background: #ffffff; font-weight: 600; white-space: nowrap; font-size: 0.6875rem; z-index: 1;">${unitName}</td>`;
      row.values.forEach(v => {
        const ratio = v / maxVal;
        const bg = isCitations
          ? `rgba(128, 0, 0, ${Math.min(0.9, Math.max(0.04, ratio))})`
          : `rgba(37, 99, 235, ${Math.min(0.9, Math.max(0.04, ratio))})`;
        const textCol = ratio > 0.45 ? '#ffffff' : '#0f172a';
        tds += `<td style="background-color: ${bg}; color: ${textCol}; text-align: center; padding: 4px 2px; font-size: 0.625rem; font-weight: 500;" title="${unitName} (${v.toLocaleString()} ${isCitations ? 'cits' : 'pubs'})">${v ? v.toLocaleString() : '-'}</td>`;
      });
      trs += `<tr>${tds}</tr>`;
    });

    return `
      <table class="data-table" style="font-size: 0.6875rem; border-collapse: collapse; min-width: 800px;">
        <thead><tr>${ths}</tr></thead>
        <tbody>${trs}</tbody>
      </table>
    `;
  }

  const containerPubs = document.getElementById('container-yw-pubs-heatmap');
  if (containerPubs) containerPubs.innerHTML = buildMatrixHtml(pubsMatrix, false);

  const containerCits = document.getElementById('container-yw-cits-heatmap');
  if (containerCits) containerCits.innerHTML = buildMatrixHtml(citsMatrix, true);
}

async function renderYearWiseRankingAndComparison(level, singleYear, startYear, endYear) {
  const queryParams = new URLSearchParams();
  if (singleYear) queryParams.set('year', singleYear);
  else {
    queryParams.set('start_year', startYear);
    queryParams.set('end_year', endYear);
  }
  queryParams.set('limit', '10');
  queryParams.set('sort_by', 'pubs_desc');

  let endpoint = `/api/year_wise/${level}s?${queryParams.toString()}`;
  try {
    const res = await fetch(endpoint);
    const data = await res.json();
    const records = data.records || [];

    const unitKey = level === 'department' ? 'Department' : (level === 'faculty' ? 'Faculty' : 'Institute');
    const labels = records.map(r => r[unitKey].length > 22 ? r[unitKey].substring(0, 20) + '...' : r[unitKey]);
    const pubs = records.map(r => r.Total_Publications);
    const cits = records.map(r => r.Total_Citations);

    // 1. Ranking Bar Chart
    const ctxRank = document.getElementById('chart-yw-ranking-bar')?.getContext('2d');
    if (ctxRank && window.Chart) {
      if (charts['yw-ranking-bar']) charts['yw-ranking-bar'].destroy();

      charts['yw-ranking-bar'] = new Chart(ctxRank, {
        type: 'bar',
        data: {
          labels: labels,
          datasets: [{
            label: 'Total Publications',
            data: pubs,
            backgroundColor: '#c2950dff',
            borderRadius: 4
          }]
        },
        options: {
          indexAxis: 'y',
          responsive: true,
          maintainAspectRatio: false,
          layout: { padding: { right: 85 } },
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                title: (items) => records[items[0].dataIndex][unitKey],
                label: (item) => `Publications: ${item.raw.toLocaleString()} (${records[item.dataIndex].Publication_Contribution_Pct}%)`
              }
            }
          },
          scales: {
            x: { beginAtZero: true, grace: '15%' }
          }
        },
        plugins: [countLabelsPlugin]
      });
    }

    // 2. Dual Axis Comparison Chart
    const ctxComp = document.getElementById('chart-yw-comp-chart')?.getContext('2d');
    if (ctxComp && window.Chart) {
      if (charts['yw-comp-chart']) charts['yw-comp-chart'].destroy();

      charts['yw-comp-chart'] = new Chart(ctxComp, {
        type: 'bar',
        data: {
          labels: labels,
          datasets: [
            {
              label: 'Total Publications',
              data: pubs,
              backgroundColor: '#2563eb',
              yAxisID: 'y'
            },
            {
              label: 'Total Citations',
              data: cits,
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
            y: { type: 'linear', position: 'left', beginAtZero: true, title: { display: true, text: 'Publications' } },
            y1: { type: 'linear', position: 'right', beginAtZero: true, grid: { drawOnChartArea: false }, title: { display: true, text: 'Total Citations' } }
          }
        }
      });
    }

  } catch (err) {
    console.error('Error rendering year-wise rankings:', err);
  }
}

function switchYearWiseTableTab(tab) {
  activeYearWiseTab = tab;
  selectedYearWiseEntity = '';

  ['dept', 'fac', 'inst'].forEach(t => {
    const btn = document.getElementById(`btn-tab-${t}`);
    if (btn) btn.className = 'btn btn-outline';
  });

  const activeBtn = document.getElementById(tab === 'department' ? 'btn-tab-dept' : (tab === 'faculty' ? 'btn-tab-fac' : 'btn-tab-inst'));
  if (activeBtn) activeBtn.className = 'btn btn-primary';

  populateYearWiseEntityDropdown(tab);
  loadYearWiseTable(1);
}

async function loadYearWiseTable(page = 1) {
  currentYearWisePage = page;
  const level = activeYearWiseTab;
  const singleYear = document.getElementById('yw-year-select')?.value;
  const startYear = document.getElementById('yw-start-year')?.value;
  const endYear = document.getElementById('yw-end-year')?.value;
  const search = document.getElementById('yw-table-search')?.value || '';

  const params = new URLSearchParams();
  params.set('page', page);
  params.set('limit', '20');
  params.set('search', search);
  if (singleYear) params.set('year', singleYear);
  else {
    if (startYear) params.set('start_year', startYear);
    if (endYear) params.set('end_year', endYear);
  }
  if (selectedYearWiseEntity) params.set(level, selectedYearWiseEntity);

  const thead = document.getElementById('thead-year-wise');
  const tbody = document.getElementById('tbody-year-wise');
  if (!thead || !tbody) return;

  if (level === 'faculty') {
    thead.innerHTML = `
      <tr>
        <th style="width: 70px;">Year</th>
        <th>Faculty</th>
        <th>Total Publications</th>
        <th>Total Citations</th>
        <th>Avg Citations</th>
        <th>Pub Contribution (%)</th>
        <th>Citation Contribution (%)</th>
      </tr>
    `;
  } else if (level === 'institute') {
    thead.innerHTML = `
      <tr>
        <th style="width: 70px;">Year</th>
        <th>Institute</th>
        <th>Total Publications</th>
        <th>Total Citations</th>
        <th>Avg Citations</th>
        <th>Pub Contribution (%)</th>
        <th>Citation Contribution (%)</th>
      </tr>
    `;
  } else {
    thead.innerHTML = `
      <tr>
        <th style="width: 70px;">Year</th>
        <th>Department</th>
        <th>Institute</th>
        <th>Faculty</th>
        <th>Total Publications</th>
        <th>Total Citations</th>
        <th>Avg Citations</th>
        <th>Pub Contribution (%)</th>
        <th>Citation Contribution (%)</th>
      </tr>
    `;
  }

  try {
    const res = await fetch(`/api/year_wise/${level}s?${params.toString()}`);
    const data = await res.json();

    tbody.innerHTML = '';
    (data.records || []).forEach(r => {
      const tr = document.createElement('tr');
      if (level === 'faculty') {
        tr.innerHTML = `
          <td><strong>${r.Year}</strong></td>
          <td><strong>${r.Faculty}</strong></td>
          <td><strong>${r.Total_Publications.toLocaleString()}</strong></td>
          <td><strong style="color: #172B4D;">${r.Total_Citations.toLocaleString()}</strong></td>
          <td>${r.Avg_Citations}</td>
          <td><span class="badge badge-blue">${r.Publication_Contribution_Pct}%</span></td>
          <td><span class="badge badge-gold">${r.Citation_Contribution_Pct}%</span></td>
        `;
      } else if (level === 'institute') {
        tr.innerHTML = `
          <td><strong>${r.Year}</strong></td>
          <td><strong>${r.Institute}</strong></td>
          <td><strong>${r.Total_Publications.toLocaleString()}</strong></td>
          <td><strong style="color: #172B4D;">${r.Total_Citations.toLocaleString()}</strong></td>
          <td>${r.Avg_Citations}</td>
          <td><span class="badge badge-blue">${r.Publication_Contribution_Pct}%</span></td>
          <td><span class="badge badge-gold">${r.Citation_Contribution_Pct}%</span></td>
        `;
      } else {
        tr.innerHTML = `
          <td><strong>${r.Year}</strong></td>
          <td><strong>${r.Department}</strong></td>
          <td><small>${r.Institute}</small></td>
          <td><small>${r.Faculty}</small></td>
          <td><strong>${r.Total_Publications.toLocaleString()}</strong></td>
          <td><strong style="color: #172B4D;">${r.Total_Citations.toLocaleString()}</strong></td>
          <td>${r.Avg_Citations}</td>
          <td><span class="badge badge-blue">${r.Publication_Contribution_Pct}%</span></td>
          <td><span class="badge badge-gold">${r.Citation_Contribution_Pct}%</span></td>
        `;
      }
      tbody.appendChild(tr);
    });

    const totalPages = Math.ceil(data.total / data.limit) || 1;
    document.getElementById('yw-page-info').textContent = `Showing page ${page} of ${totalPages.toLocaleString()} (${data.total.toLocaleString()} total unit-year observations)`;
    document.getElementById('yw-prev-btn').disabled = (page <= 1);
    document.getElementById('yw-next-btn').disabled = (page >= totalPages);
  } catch (err) {
    console.error('Error loading year-wise table:', err);
  }
}

function prevYearWisePage() {
  if (currentYearWisePage > 1) loadYearWiseTable(currentYearWisePage - 1);
}

function nextYearWisePage() {
  loadYearWiseTable(currentYearWisePage + 1);
}

function onYearWiseTableSearch() {
  loadYearWiseTable(1);
}

function exportYearWiseCSV() {
  const level = activeYearWiseTab;
  const singleYear = document.getElementById('yw-year-select')?.value;
  let url = `/api/export/year_wise_csv?level=${level}`;
  if (singleYear) url += `&year=${singleYear}`;
  window.open(url, '_blank');
}

function resetYearWiseFilters() {
  const levelSel = document.getElementById('yw-level-select');
  if (levelSel) levelSel.value = 'department';
  const yrSel = document.getElementById('yw-year-select');
  if (yrSel) yrSel.value = '';
  const sYr = document.getElementById('yw-start-year');
  if (sYr) sYr.value = 1990;
  const eYr = document.getElementById('yw-end-year');
  if (eYr) eYr.value = 2026;
  const unitSel = document.getElementById('yw-unit-select');
  if (unitSel) unitSel.value = '';
  const metricSel = document.getElementById('yw-metric-select');
  if (metricSel) metricSel.value = 'both';

  onYearWiseLevelChange();
}

// ==========================================
// ENTITY COMBOBOX — Table Row Filter
// ==========================================

function getEntityDefaultLabel(tab) {
  if (tab === 'faculty') return 'All Faculties';
  if (tab === 'institute') return 'All Institutes';
  return 'All Departments';
}

function getEntitySearchPlaceholder(tab) {
  if (tab === 'faculty') return 'Search faculties...';
  if (tab === 'institute') return 'Search institutes...';
  return 'Search departments...';
}

function populateYearWiseEntityDropdown(tab) {
  selectedYearWiseEntity = '';
  const label = document.getElementById('yw-entity-label');
  const filterInput = document.getElementById('yw-entity-filter-input');
  const menu = document.getElementById('yw-entity-menu');
  if (label) label.textContent = getEntityDefaultLabel(tab);
  if (filterInput) {
    filterInput.placeholder = getEntitySearchPlaceholder(tab);
    filterInput.value = '';
  }
  if (menu) menu.style.display = 'none';
  const trigger = document.getElementById('yw-entity-trigger');
  if (trigger) trigger.setAttribute('aria-expanded', 'false');
  renderYearWiseEntityOptions('');
}

function renderYearWiseEntityOptions(filter) {
  const container = document.getElementById('yw-entity-options');
  if (!container) return;
  const tab = activeYearWiseTab;
  const list = (yearWiseEntities[tab] || []);
  const q = (filter || '').toLowerCase();
  const filtered = q ? list.filter(e => e.toLowerCase().includes(q)) : list;

  const defaultLabel = getEntityDefaultLabel(tab);
  let html = `<div class="yw-entity-option" role="option" onclick="selectYearWiseEntity('')"
    style="padding:7px 12px;cursor:pointer;font-size: 0.8125rem;color:#555;border-radius:4px;${!selectedYearWiseEntity ? 'background:#f0f4fa;font-weight:600;' : ''}">
    ${defaultLabel}
  </div>`;
  filtered.forEach(e => {
    const isActive = e === selectedYearWiseEntity;
    html += `<div class="yw-entity-option" role="option" onclick="selectYearWiseEntity('${e.replace(/'/g, "\\'")}')"
      title="${e}"
      style="padding:7px 12px;cursor:pointer;font-size: 0.8125rem;color:#172B4D;border-radius:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;${isActive ? 'background:#172B4D;color:#fff;font-weight:600;' : ''}
      ">
      ${e}
    </div>`;
  });
  container.innerHTML = html;

  // Hover effect via event delegation
  container.querySelectorAll('.yw-entity-option').forEach(el => {
    el.addEventListener('mouseenter', () => { if (!el.style.background.includes('#172B4D')) el.style.background = '#f0f4fa'; });
    el.addEventListener('mouseleave', () => { if (!el.style.background.includes('#172B4D')) el.style.background = ''; });
  });
}

function toggleYearWiseEntityMenu() {
  const menu = document.getElementById('yw-entity-menu');
  const trigger = document.getElementById('yw-entity-trigger');
  if (!menu) return;
  const isOpen = menu.style.display !== 'none';
  if (isOpen) {
    menu.style.display = 'none';
    if (trigger) trigger.setAttribute('aria-expanded', 'false');
  } else {
    menu.style.display = 'block';
    if (trigger) trigger.setAttribute('aria-expanded', 'true');
    const fi = document.getElementById('yw-entity-filter-input');
    if (fi) { fi.value = ''; fi.focus(); }
    renderYearWiseEntityOptions('');
  }
}

function filterYearWiseEntityOptions() {
  const q = document.getElementById('yw-entity-filter-input')?.value || '';
  renderYearWiseEntityOptions(q);
}

function selectYearWiseEntity(entity) {
  selectedYearWiseEntity = entity;
  const tab = activeYearWiseTab;
  const label = document.getElementById('yw-entity-label');
  if (label) label.textContent = entity || getEntityDefaultLabel(tab);
  const menu = document.getElementById('yw-entity-menu');
  if (menu) menu.style.display = 'none';
  const trigger = document.getElementById('yw-entity-trigger');
  if (trigger) trigger.setAttribute('aria-expanded', 'false');
  loadYearWiseTable(1);
}

// Close entity menu when clicking outside
document.addEventListener('click', function (e) {
  const combobox = document.getElementById('yw-entity-combobox');
  const menu = document.getElementById('yw-entity-menu');
  if (combobox && menu && !combobox.contains(e.target)) {
    menu.style.display = 'none';
    const trigger = document.getElementById('yw-entity-trigger');
    if (trigger) trigger.setAttribute('aria-expanded', 'false');
  }
});
