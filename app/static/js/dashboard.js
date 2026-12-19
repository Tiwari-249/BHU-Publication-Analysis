// BHU Institutional Research Analytics & Scientometric Intelligence Platform
// Interactive Dashboard Controller

let currentResearcherPage = 1;
let totalResearcherPages = 1;
let researchersRequestId = 0;
let researchersLoadedOnce = false;
let currentExplorerPage = 1;
let networkInstance = null;
let charts = {};

function escapeHtml(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

// Native Chart.js Count Labels Plugin for Bar Charts
const countLabelsPlugin = {
  id: 'countLabelsPlugin',
  afterDatasetsDraw(chart, args, options) {
    const { ctx } = chart;
    ctx.save();
    chart.data.datasets.forEach((dataset, i) => {
      const meta = chart.getDatasetMeta(i);
      meta.data.forEach((bar, index) => {
        const val = dataset.data[index];
        if (val !== null && val !== undefined) {
          const formatted = Number(val).toLocaleString() + ' pubs';
          const fontScale = parseFloat(document.documentElement.style.getPropertyValue('--bhu-font-scale') || '1') || 1;
          const labelPx = Math.round(11 * fontScale * 10) / 10;
          ctx.font = `bold ${labelPx}px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif`;
          ctx.fillStyle = options.color || '#334155';

          if (chart.options.indexAxis === 'y') {
            // Horizontal bar: render just to the right of the bar tip
            ctx.textAlign = 'left';
            ctx.textBaseline = 'middle';
            ctx.fillText(formatted, bar.x + 8, bar.y);
          } else {
            // Vertical bar: render above the bar top
            ctx.textAlign = 'center';
            ctx.textBaseline = 'bottom';
            ctx.fillText(formatted, bar.x, bar.y - 4);
          }
        }
      });
    });
    ctx.restore();
  }
};

document.addEventListener('DOMContentLoaded', () => {
  // Global Chart.js 
  if (window.Chart) {
    Chart.defaults.font.family = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
    Chart.defaults.color = '#65717D';
    Chart.defaults.plugins.tooltip.backgroundColor = '#173F60';
    Chart.defaults.plugins.tooltip.titleColor = '#FFFFFF';
    Chart.defaults.plugins.tooltip.bodyColor = '#E7C65B';
    Chart.defaults.plugins.tooltip.padding = 10;
    Chart.defaults.plugins.tooltip.cornerRadius = 8;
    Chart.defaults.plugins.tooltip.borderColor = '#194C70';
    Chart.defaults.plugins.tooltip.borderWidth = 1;

    // Safe, native Chart.js animations (respecting reduced-motion)
    const motionQuery = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
    const applyChartAnimations = (reduced) => {
      if (reduced) {
        Chart.defaults.animation = false;
        return;
      }
      if (!Chart.defaults.animation || typeof Chart.defaults.animation !== 'object') {
        Chart.defaults.animation = {};
      }
      Chart.defaults.animation.duration = 1100;
      Chart.defaults.animation.easing = 'easeOutCubic';

      // Vertical bar charts: grow from bottom baseline with subtle stagger
      if (Chart.overrides.bar) {
        Chart.overrides.bar.animations = {
          y: {
            duration: 1100,
            easing: 'easeOutCubic',
            from(ctx) {
              if (ctx.type !== 'data' || ctx.mode !== 'default') return undefined;
              if (ctx.chart && ctx.chart.options && ctx.chart.options.indexAxis === 'y') return undefined;
              const yScale = ctx.chart && ctx.chart.scales && ctx.chart.scales[(ctx.dataset && ctx.dataset.yAxisID) || 'y'];
              return yScale ? yScale.getPixelForValue(0) : undefined;
            },
            delay(ctx) {
              if (ctx.type !== 'data' || ctx.mode !== 'default') return 0;
              if (ctx.chart && ctx.chart.options && ctx.chart.options.indexAxis === 'y') return 0;
              return Math.min((ctx.dataIndex || 0) * 30 + (ctx.datasetIndex || 0) * 60, 400);
            }
          }
        };
      }

      if (Chart.overrides.pie && Chart.overrides.pie.animation) {
        Chart.overrides.pie.animation.animateRotate = true;
      }
      if (Chart.overrides.doughnut && Chart.overrides.doughnut.animation) {
        Chart.overrides.doughnut.animation.animateRotate = true;
      }
    };

    applyChartAnimations(Boolean(motionQuery && motionQuery.matches));
    if (motionQuery && typeof motionQuery.addEventListener === 'function') {
      motionQuery.addEventListener('change', (e) => applyChartAnimations(e.matches));
    }
  }

  initTextSizeControls();
  initNavigation();
  loadFilterOptions();
  loadDashboardData();
  initResearcherControls();
  loadResearchers(1);
  loadYearWiseModule();
});

function initResearcherControls() {
  const searchInput = document.getElementById('res-search');
  const deptSelect = document.getElementById('res-dept-filter');
  const sortSelect = document.getElementById('res-sort');

  if (searchInput) {
    searchInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        loadResearchers(1);
      }
    });
  }
  if (deptSelect) {
    deptSelect.addEventListener('change', () => loadResearchers(1));
  }
  if (sortSelect) {
    sortSelect.addEventListener('change', () => loadResearchers(1));
  }
}

let docTypesCache = null;
let docTypesFetchPromise = null;
let docTypesRendered = false;
let oaEvolutionRendered = false;
let activePaneTimer = null;
let pendingScrollResetPaneId = null;

if (typeof history !== 'undefined' && 'scrollRestoration' in history) {
  history.scrollRestoration = 'manual';
}

function resetSectionScrollPosition(targetPane) {
  const se = document.scrollingElement || document.documentElement;
  const scrollContainers = [
    se,
    document.documentElement,
    document.body,
    document.querySelector('.main-wrapper'),
    document.querySelector('.content-area'),
    targetPane
  ];

  if (typeof window.scrollTo === 'function') {
    try {
      window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
    } catch {
      window.scrollTo(0, 0);
    }
  }

  scrollContainers.forEach(el => {
    if (!el) return;
    if (typeof el.scrollTo === 'function') {
      try {
        el.scrollTo({ top: 0, left: 0, behavior: 'instant' });
      } catch {
        el.scrollTop = 0;
        el.scrollLeft = 0;
      }
    }
    el.scrollTop = 0;
    el.scrollLeft = 0;
  });

  document.querySelectorAll('.tab-pane.active .table-responsive, .yw-entity-menu').forEach(box => {
    box.scrollTop = 0;
    box.scrollLeft = 0;
  });
}

function prefetchDocumentTypes() {
  if (Array.isArray(docTypesCache)) return Promise.resolve(docTypesCache);
  if (docTypesFetchPromise) return docTypesFetchPromise;

  docTypesFetchPromise = fetch('/api/document_types')
    .then(res => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    })
    .then(docs => {
      docTypesCache = Array.isArray(docs) ? docs : [];
      return docTypesCache;
    })
    .catch(err => {
      docTypesFetchPromise = null;
      throw err;
    });

  return docTypesFetchPromise;
}

async function ensurePublicationsPaneLoaded() {
  const loadingEl = document.getElementById('doc-types-loading');

  if (!docTypesRendered) {
    if (loadingEl && !Array.isArray(docTypesCache)) {
      loadingEl.hidden = false;
    }
    try {
      const docs = await prefetchDocumentTypes();
      if (Array.isArray(docs) && !docTypesRendered) {
        renderDocumentTypes(docs);
        docTypesRendered = true;
      }
    } catch (err) {
      console.error('Error loading document types:', err);
    } finally {
      if (loadingEl) loadingEl.hidden = true;
    }
  }

  if (!oaEvolutionRendered) {
    renderOpenAccessEvolution();
    oaEvolutionRendered = true;
  }
}

function activateDashboardPane(targetPaneId, { updateHistory = true } = {}) {
  const targetPane = document.getElementById(targetPaneId);
  if (!targetPane) return;

  const navItems = document.querySelectorAll('.nav-item');
  const panes = document.querySelectorAll('.tab-pane');

  navItems.forEach(n => {
    n.classList.toggle('active', n.getAttribute('data-pane') === targetPaneId);
  });
  panes.forEach(p => p.classList.remove('active'));
  targetPane.classList.add('active');

  pendingScrollResetPaneId = targetPaneId;
  resetSectionScrollPosition(targetPane);

  if (updateHistory && typeof history !== 'undefined' && typeof history.pushState === 'function') {
    const hash = targetPaneId === 'pane-overview' ? '#overview' : `#${targetPaneId.replace(/^pane-/, '')}`;
    if (window.location.hash !== hash) {
      history.pushState({ paneId: targetPaneId }, '', hash);
    }
  }

  if (typeof requestAnimationFrame === 'function') {
    requestAnimationFrame(() => {
      if (pendingScrollResetPaneId === targetPaneId) {
        resetSectionScrollPosition(targetPane);
      }
      requestAnimationFrame(() => {
        if (pendingScrollResetPaneId === targetPaneId) {
          resetSectionScrollPosition(targetPane);
        }
      });
    });
  }

  if (targetPaneId === 'pane-publications') {
    ensurePublicationsPaneLoaded();
  }

  const paneTitles = {
    'pane-overview': { title: 'Institutional Overview & Executive Scorecard', desc: 'Comprehensive Scientometric Analytics of 48,677 Scopus Publication Baseline (1903–2027)' },
    'pane-publications': { title: 'Publication Output & Document Types', desc: 'Distribution across Articles, Reviews, Conference Papers, and Open Access Evolution' },
    'pane-departments': { title: 'Department-Wise Scientometric Performance', desc: 'Detailed Analytics across 110 Identified Academic Departments and Centers' },
    'pane-institutes': { title: 'Institute & Faculty Research Performance', desc: 'Comparative Analysis across 17 University Institutes, Faculties, and Schools' },
    'pane-researchers': { title: 'Faculty and Researcher Publications', desc: 'Individual Faculty & Researcher Publication Output, Total Citations, and Scholarly Performance' },
    'pane-year-wise-analysis': { title: 'Year-Wise Research Output and Citation Analysis', desc: 'Annual Productivity Trends, Disciplinary Comparisons, and Total Citations across Departments, Faculties, and Institutes (1903–2027)' },
    'pane-international': { title: 'International Research Collaboration & Global Footprint', desc: 'Global Co-authorship Networks across 92 Countries, Continental Distributions, and Cross-Country Scientometric Impact' },
    'pane-indian-universities': { title: 'Indian University & National Institutional Collaboration', desc: 'Synergy with 8,003 Indian Institutions: Premier Central Universities, IITs, NITs, AIIMS, CSIR, and ICAR Labs' }
  };

  const info = paneTitles[targetPaneId];
  if (info) {
    const titleEl = document.getElementById('top-title');
    const descEl = document.getElementById('top-desc');
    if (titleEl) titleEl.textContent = info.title;
    if (descEl) descEl.textContent = info.desc;
  }

  if (activePaneTimer) clearTimeout(activePaneTimer);
  activePaneTimer = setTimeout(() => {
    if (targetPane) {
      targetPane.querySelectorAll('canvas').forEach(canv => {
        const chartInstance = Chart.getChart(canv);
        if (chartInstance) {
          chartInstance.resize();
          chartInstance.update('none');
        }
      });
    }
    if (targetPaneId === 'pane-researchers' && !researchersLoadedOnce) {
      loadResearchers(currentResearcherPage || 1);
    }
    if (targetPaneId === 'pane-year-wise-analysis') {
      if (!yearWiseLoadedOnce) {
        loadYearWiseModule();
      } else if (typeof applyYearWiseFilters === 'function') {
        applyYearWiseFilters();
      }
    }
    if (targetPaneId === 'pane-collaboration' && networkInstance) {
      networkInstance.fit();
    }
    if (targetPaneId === 'pane-international' && intlNetworkInstance) {
      intlNetworkInstance.fit();
    }
    if (targetPaneId === 'pane-indian-universities' && indNetworkInstance) {
      indNetworkInstance.fit();
    }
    if (pendingScrollResetPaneId === targetPaneId) {
      resetSectionScrollPosition(targetPane);
      pendingScrollResetPaneId = null;
    }
  }, 60);
}

const TEXT_SIZE_SCALES = {
  sm: 0.9,
  md: 1.0,
  lg: 1.125
};
const TEXT_SIZE_STORAGE_KEY = 'bhu_text_size';
const LEGACY_TEXT_SIZE_STORAGE_KEY = 'bhu_dashboard_text_size';

function formatRootFontPct(scale) {
  return `${parseFloat((scale * 100).toFixed(2))}%`;
}

function getStoredTextSizeMode() {
  try {
    const primary = localStorage.getItem(TEXT_SIZE_STORAGE_KEY);
    if (primary && Object.prototype.hasOwnProperty.call(TEXT_SIZE_SCALES, primary)) {
      return primary;
    }
    const legacy = localStorage.getItem(LEGACY_TEXT_SIZE_STORAGE_KEY);
    if (legacy && Object.prototype.hasOwnProperty.call(TEXT_SIZE_SCALES, legacy)) {
      return legacy;
    }
  } catch { }
  return 'md';
}

function applyTextSizeScale(mode) {
  const safeMode = Object.prototype.hasOwnProperty.call(TEXT_SIZE_SCALES, mode) ? mode : 'md';
  const rawScale = TEXT_SIZE_SCALES[safeMode];
  const clampedScale = Math.min(1.125, Math.max(0.9, rawScale));
  const pct = formatRootFontPct(clampedScale);

  document.documentElement.style.setProperty('--bhu-font-scale', String(clampedScale));
  document.documentElement.style.fontSize = pct;

  document.querySelectorAll('.gateway-textsize-btn').forEach(btn => {
    const isActive = btn.getAttribute('data-textsize') === safeMode;
    btn.classList.toggle('active', isActive);
    btn.setAttribute('aria-pressed', isActive ? 'true' : 'false');
  });

  if (window.Chart) {
    Chart.defaults.font.size = Math.round(12 * clampedScale * 10) / 10;
    Object.values(charts).forEach(chartInstance => {
      if (chartInstance && typeof chartInstance.update === 'function') {
        chartInstance.update('none');
      }
    });
  }

  try {
    localStorage.setItem(TEXT_SIZE_STORAGE_KEY, safeMode);
  } catch { }
}

function initTextSizeControls() {
  applyTextSizeScale(getStoredTextSizeMode());

  document.querySelectorAll('.gateway-textsize-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const targetMode = btn.getAttribute('data-textsize') || 'md';
      applyTextSizeScale(targetMode);
    });
  });
}

// Apply saved text-size immediately to minimize layout shift before DOMContentLoaded
try {
  const earlyMode = getStoredTextSizeMode();
  const earlyScale = TEXT_SIZE_SCALES[earlyMode];
  document.documentElement.style.setProperty('--bhu-font-scale', String(earlyScale));
  document.documentElement.style.fontSize = formatRootFontPct(earlyScale);
} catch { }

// Navigation Handling
function initNavigation() {
  const navItems = document.querySelectorAll('.nav-item');

  ['wheel', 'touchmove', 'keydown'].forEach(evtName => {
    window.addEventListener(evtName, (ev) => {
      if (evtName === 'keydown' && !['ArrowDown', 'ArrowUp', 'PageDown', 'PageUp', 'Space', 'Home', 'End'].includes(ev.code)) {
        return;
      }
      pendingScrollResetPaneId = null;
    }, { passive: true });
  });

  let resizeTimer;
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      if (charts.annualPubs) {
        charts.annualPubs.resize();
      }
      Object.values(charts).forEach(c => {
        if (c && typeof c.resize === 'function') c.resize();
      });
    }, 100);
  });

  navItems.forEach(item => {
    item.addEventListener('click', () => {
      const targetPaneId = item.getAttribute('data-pane');
      if (typeof item.blur === 'function') item.blur();
      activateDashboardPane(targetPaneId, { updateHistory: true });
    });
  });

  window.addEventListener('popstate', (event) => {
    const fromState = event.state && event.state.paneId;
    const rawHash = (window.location.hash || '').replace(/^#/, '');
    const fromHash = rawHash ? (rawHash === 'overview' ? 'pane-overview' : `pane-${rawHash}`) : 'pane-overview';
    const targetPaneId = document.getElementById(fromState) ? fromState : (document.getElementById(fromHash) ? fromHash : 'pane-overview');
    activateDashboardPane(targetPaneId, { updateHistory: false });
  });

  window.addEventListener('pageshow', () => {
    const activePane = document.querySelector('.tab-pane.active');
    resetSectionScrollPosition(activePane);
  });

  const initialHash = (window.location.hash || '').replace(/^#/, '');
  const initialPaneId = initialHash && initialHash !== 'overview' && document.getElementById(`pane-${initialHash}`)
    ? `pane-${initialHash}`
    : 'pane-overview';

  if (typeof history !== 'undefined' && typeof history.replaceState === 'function') {
    history.replaceState({ paneId: initialPaneId }, '', window.location.hash || '#overview');
  }
  if (initialPaneId !== 'pane-overview') {
    activateDashboardPane(initialPaneId, { updateHistory: false });
  } else {
    resetSectionScrollPosition(document.getElementById('pane-overview'));
  }
}

// Load Dropdown Options
async function loadFilterOptions() {
  try {
    const res = await fetch('/api/filter_options');
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);

    // Departments
    const deptSelects = [
      document.getElementById('select-dept-profile'),
      document.getElementById('res-dept-filter'),
      document.getElementById('exp-dept')
    ];
    deptSelects.forEach(sel => {
      if (!sel) return;
      sel.innerHTML = '<option value="">All Departments</option>';
      (data.departments || []).forEach(d => {
        const opt = document.createElement('option');
        opt.value = d;
        opt.textContent = d;
        sel.appendChild(opt);
      });
    });

    // Institutes
    const instSelect = document.getElementById('exp-inst');
    if (instSelect) {
      instSelect.innerHTML = '<option value="">All Institutes</option>';
      (data.institutes || []).forEach(i => {
        const opt = document.createElement('option');
        opt.value = i;
        opt.textContent = i;
        instSelect.appendChild(opt);
      });
    }

    // Doc Types
    const docSelect = document.getElementById('exp-doctype');
    if (docSelect) {
      docSelect.innerHTML = '<option value="">All Document Types</option>';
      (data.doc_types || []).forEach(dt => {
        const opt = document.createElement('option');
        opt.value = dt;
        opt.textContent = dt;
        docSelect.appendChild(opt);
      });
    }
  } catch (err) {
    console.error('Error loading filter options:', err);
  }
}

// Load Core Data & Render Charts
async function loadDashboardData() {
  // 1. KPIs & 2. Annual Trends (fetched concurrently without stale caching)
  const kpiPromise = (async () => {
    try {
      const kpiRes = await fetch('/api/kpis', { cache: 'no-store' });
      if (!kpiRes.ok) throw new Error(`HTTP ${kpiRes.status}`);
      const kpis = await kpiRes.json();
      renderKPIs(kpis);
    } catch (err) {
      console.error('Error loading KPIs:', err);
    }
  })();

  const trendsPromise = (async () => {
    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        const trendsRes = await fetch('/api/annual_trends', { cache: 'no-store' });
        if (!trendsRes.ok) throw new Error(`HTTP ${trendsRes.status}`);
        const trends = await trendsRes.json();
        if (Array.isArray(trends) && trends.length > 0) {
          renderAnnualCharts(trends);
          renderAnnualTable(trends);
          return;
        }
        throw new Error('Empty annual_trends payload');
      } catch (err) {
        if (attempt === 1) {
          console.error('Error loading annual trends:', err);
        }
      }
    }
  })();

  await Promise.all([kpiPromise, trendsPromise]);

  // Pre-fetch Document Types immediately in background without waiting on Departments/Institutes
  prefetchDocumentTypes().catch(err => console.error('Error prefetching document types:', err));

  // 3. Departments
  try {
    const deptRes = await fetch('/api/departments');
    if (!deptRes.ok) throw new Error(`HTTP ${deptRes.status}`);
    const depts = await deptRes.json();
    if (Array.isArray(depts)) {
      renderDepartmentTable(depts);
      renderTopDepartmentsChart(depts.slice(0, 10));
      renderDepartmentRankingChart(depts.slice(0, 15));
    }
  } catch (err) {
    console.error('Error loading departments:', err);
  }

  // 4. Institutes
  try {
    const instRes = await fetch('/api/institutes');
    if (!instRes.ok) throw new Error(`HTTP ${instRes.status}`);
    const insts = await instRes.json();
    if (Array.isArray(insts)) {
      renderInstitutes(insts);
    }
  } catch (err) {
    console.error('Error loading institutes:', err);
  }

  // 5. Render Publication Output charts immediately only if that pane is active; otherwise defer until visited
  const pubPane = document.getElementById('pane-publications');
  if (pubPane && pubPane.classList.contains('active')) {
    ensurePublicationsPaneLoaded();
  }

  // 7. Collaboration Networks & Directories

  try {
    loadInternationalData();
  } catch (err) {
    console.error('Error loading international collab:', err);
  }

  try {
    loadIndianCollaborationData();
  } catch (err) {
    console.error('Error loading Indian collab:', err);
  }
}

function renderKPIs(kpis) {
  const setEl = (id, val) => {
    const el = document.getElementById(id);
    if (el && val !== undefined && val !== null) {
      el.textContent = typeof val === 'number' ? val.toLocaleString() : val;
    }
  };

  const totalPubs = kpis.total_publications || kpis.total_records || 48676;
  const totalCits = kpis.total_citations || 1093423;
  const hIndex = kpis.institutional_h_index || 291;
  const totalDepts = kpis.total_departments || 110;
  const totalResearchers = kpis.total_researchers || 87971;

  // Header Badges
  setEl('badge-total', totalPubs);
  setEl('badge-cits', totalCits);
  setEl('badge-h', hIndex);

  // University Overview Headline KPIs
  setEl('kpi-records', totalPubs);
  setEl('kpi-citations', totalCits);
  setEl('kpi-hindex', hIndex);
  setEl('kpi-researchers', totalResearchers);
  setEl('kpi-depts', totalDepts);

  // International Collaboration Indicators in Overview
  setEl('kpi-intl-pubs', kpis.international_collaborative_publications || kpis.international_collaborations || 8916);
  setEl('kpi-intl-countries', kpis.collaborating_countries || 92);
  setEl('kpi-intl-insts', kpis.international_collaborating_institutions || 5038);
  setEl('kpi-intl-researchers', kpis.international_collaborating_researchers || 28450);
}

function renderAnnualCharts(trends) {
  // Annual Research Productivity & Citation Accumulation: Filtered strictly for 2000 to 2027
  const recentTrends = (Array.isArray(trends) ? trends : [])
    .filter(t => {
      const yr = Number(t && t.year);
      return Number.isFinite(yr) && yr >= 2000 && yr <= 2027;
    })
    .sort((a, b) => Number(a.year) - Number(b.year));

  const years = recentTrends.map(t => Number(t.year));
  const pubs = recentTrends.map(t => {
    const n = Number(t.total_pubs ?? t.publications ?? 0);
    return Number.isFinite(n) ? n : 0;
  });
  const cits = recentTrends.map(t => {
    const n = Number(t.total_cits ?? t.citations ?? 0);
    return Number.isFinite(n) ? n : 0;
  });

  if (recentTrends.length === 0 || (Math.max(...pubs, 0) <= 0 && Math.max(...cits, 0) <= 0)) {
    console.warn('Skipping Publications & Citations By Year chart render: missing numeric annual trend data');
    return;
  }

  // Combo Chart (Bar + Line Graph): Annual Publications as Bars, Annual Citations as Line
  const ctxPubs = document.getElementById('chart-annual-pubs');
  if (ctxPubs && window.Chart) {
    if (charts.annualPubs) charts.annualPubs.destroy();

    charts.annualPubs = new Chart(ctxPubs, {
      type: 'bar',
      data: {
        labels: years,
        datasets: [
          {
            type: 'bar',
            label: 'Annual Publications',
            data: pubs,
            backgroundColor: '#194C70',
            borderColor: '#194C70',
            borderWidth: 1,
            borderRadius: 3,
            hoverBackgroundColor: '#173F60',
            hoverBorderColor: '#173F60',
            yAxisID: 'y1',
            order: 2
          },
          {
            type: 'line',
            label: 'Annual Citations',
            data: cits,
            borderColor: '#C9A227',
            backgroundColor: 'rgba(231, 198, 91, 0.16)',
            borderWidth: 2.5,
            pointRadius: 3.5,
            pointHoverRadius: 6,
            pointBackgroundColor: '#E7C65B',
            pointBorderColor: '#173F60',
            pointBorderWidth: 1.5,
            fill: false,
            tension: 0.3,
            yAxisID: 'y',
            order: 1
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        resizeDelay: 50,
        layout: {
          padding: { top: 6, right: 8, bottom: 6, left: 4 }
        },
        interaction: {
          mode: 'index',
          intersect: false
        },
        plugins: {
          legend: {
            display: true,
            position: 'top',
            align: 'end',
            labels: {
              boxWidth: 14,
              boxHeight: 14,
              padding: 14,
              usePointStyle: true,
              pointStyle: 'circle',
              font: { family: "'Inter', sans-serif", size: 12, weight: 600 },
              color: '#263238'
            }
          },
          tooltip: {
            titleFont: { family: "'Poppins', sans-serif", size: 13, weight: 600 },
            bodyFont: { family: "'Inter', sans-serif", size: 12 },
            padding: 12,
            callbacks: {
              label: (item) => {
                const label = item.dataset.label || '';
                const val = item.raw || 0;
                return ` ${label}: ${val.toLocaleString()}`;
              }
            }
          }
        },
        scales: {
          x: {
            grid: { display: false },
            title: {
              display: true,
              text: 'Publication Year (2000–2027)',
              font: { family: "'Inter', sans-serif", size: 12, weight: 600 },
              color: '#194C70'
            },
            ticks: {
              autoSkip: true,
              maxTicksLimit: 28,
              maxRotation: 45,
              minRotation: 0,
              font: { family: "'Inter', sans-serif", size: 10 },
              color: '#65717D'
            }
          },
          y: {
            type: 'linear',
            display: true,
            position: 'left',
            beginAtZero: true,
            title: {
              display: true,
              text: 'Annual Citations',
              font: { family: "'Inter', sans-serif", size: 12, weight: 600 },
              color: '#9B7A14'
            },
            grid: {
              color: '#DCE3EB'
            },
            ticks: {
              font: { family: "'Inter', sans-serif", size: 11 },
              color: '#8D6E10',
              callback: (val) => Number(val).toLocaleString()
            }
          },
          y1: {
            type: 'linear',
            display: true,
            position: 'right',
            beginAtZero: true,
            title: {
              display: true,
              text: 'Annual Publications',
              font: { family: "'Inter', sans-serif", size: 12, weight: 600 },
              color: '#194C70'
            },
            grid: {
              drawOnChartArea: false
            },
            ticks: {
              font: { family: "'Inter', sans-serif", size: 11 },
              color: '#194C70',
              callback: (val) => Number(val).toLocaleString()
            }
          }
        }
      }
    });
  }

  // Destroy previous instance of annualCits if it exists
  const ctxCits = document.getElementById('chart-annual-cits');
  if (ctxCits && charts.annualCits) {
    charts.annualCits.destroy();
    charts.annualCits = null;
  }
}

let annualTableRows = [];
let currentAnnualPage = 1;
let annualPageSize = 10;

function formatAvgCits(val) {
  const num = Number(val);
  return Number.isFinite(num) ? num.toFixed(3) : (val ?? '0.000');
}

function renderAnnualTable(trends) {
  annualTableRows = [...(trends || [])].reverse();
  currentAnnualPage = 1;
  renderAnnualTablePage();
}

function onAnnualPageSizeChange() {
  const sel = document.getElementById('annual-page-size');
  annualPageSize = sel ? (parseInt(sel.value, 10) || 10) : 10;
  currentAnnualPage = 1;
  renderAnnualTablePage();
}

function goToAnnualPage(page) {
  const totalPages = Math.max(1, Math.ceil(annualTableRows.length / annualPageSize));
  const target = Math.min(Math.max(1, page), totalPages);
  if (target === currentAnnualPage && document.querySelector('#table-annual tbody')?.children.length) return;
  currentAnnualPage = target;
  renderAnnualTablePage();
}

function resetAnnualTable() {
  const sel = document.getElementById('annual-page-size');
  if (sel) sel.value = '10';
  annualPageSize = 10;
  currentAnnualPage = 1;
  renderAnnualTablePage();
}

function renderTablePagination({ infoId, numbersId, prevBtnId, nextBtnId, page, total, limit, onPageChange }) {
  const totalPages = Math.max(1, Math.ceil((total || 0) / limit));
  const safePage = Math.min(Math.max(1, page || 1), totalPages);
  const startIdx = total === 0 ? 0 : (safePage - 1) * limit + 1;
  const endIdx = Math.min(safePage * limit, total || 0);

  const infoEl = document.getElementById(infoId);
  if (infoEl) {
    infoEl.textContent = total === 0
      ? 'Showing 0 of 0 records (Page 1 of 1)'
      : `Showing ${startIdx.toLocaleString()}–${endIdx.toLocaleString()} of ${total.toLocaleString()} records (Page ${safePage.toLocaleString()} of ${totalPages.toLocaleString()})`;
  }

  const prevBtn = document.getElementById(prevBtnId);
  const nextBtn = document.getElementById(nextBtnId);
  if (prevBtn) prevBtn.disabled = safePage <= 1;
  if (nextBtn) nextBtn.disabled = safePage >= totalPages;

  const numbersEl = document.getElementById(numbersId);
  if (numbersEl) {
    numbersEl.innerHTML = '';
    const pagesToShow = [];
    for (let p = 1; p <= totalPages; p++) {
      if (p === 1 || p === totalPages || Math.abs(p - safePage) <= 1) {
        pagesToShow.push(p);
      } else if (pagesToShow[pagesToShow.length - 1] !== '...') {
        pagesToShow.push('...');
      }
    }

    pagesToShow.forEach(p => {
      if (p === '...') {
        const span = document.createElement('span');
        span.textContent = '…';
        span.style.padding = '0 4px';
        span.style.color = 'var(--bhu-text-muted)';
        numbersEl.appendChild(span);
      } else {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = p === safePage ? 'btn btn-primary' : 'btn btn-outline';
        btn.textContent = String(p);
        btn.style.padding = '5px 10px';
        btn.style.minWidth = '34px';
        btn.setAttribute('aria-current', p === safePage ? 'page' : 'false');
        btn.onclick = () => onPageChange(p);
        numbersEl.appendChild(btn);
      }
    });
  }
}

function renderAnnualTablePage() {
  const tbody = document.querySelector('#table-annual tbody');
  if (!tbody) return;
  tbody.innerHTML = '';

  const total = annualTableRows.length;
  const totalPages = Math.max(1, Math.ceil(total / annualPageSize));
  if (currentAnnualPage > totalPages) currentAnnualPage = totalPages;

  const startIdx = (currentAnnualPage - 1) * annualPageSize;
  const endIdx = Math.min(startIdx + annualPageSize, total);
  const pageRows = annualTableRows.slice(startIdx, endIdx);

  pageRows.forEach(t => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${t.year}</strong></td>
      <td>${t.total_pubs.toLocaleString()}</td>
      <td>${t.unique_pubs.toLocaleString()}</td>
      <td>${t.total_cits.toLocaleString()}</td>
      <td>${formatAvgCits(t.avg_cits)}</td>
      <td>${t.intl_collab.toLocaleString()}</td>
      <td>${t.interdept_collab.toLocaleString()}</td>
    `;
    tbody.appendChild(tr);
  });

  renderTablePagination({
    infoId: 'annual-page-info',
    numbersId: 'annual-page-numbers',
    prevBtnId: 'annual-prev-btn',
    nextBtnId: 'annual-next-btn',
    page: currentAnnualPage,
    total,
    limit: annualPageSize,
    onPageChange: goToAnnualPage
  });
}

function renderTopDepartmentsChart(topDepts) {
  const ctx = document.getElementById('chart-top-depts');
  if (!ctx || !window.Chart) return;

  const topDeptColors = [
    '#194C70', // Primary Navy
    '#173F60', // Dark Navy
    '#25608A', // Medium Navy
    '#3476A3', // Slate Blue
    '#E7C65B', // BHU Golden Yellow
    '#C8A63C', // Deep Gold
    '#4A8BB6', // Steel Blue
    '#66A0C7', // Light Steel Blue
    '#2E5A78', // Deep Slate
    '#7D97AC'  // Muted Slate
  ];

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: topDepts.map(d => d.Department.replace('Department of ', '').replace('Institute of ', '')),
      datasets: [{
        label: 'Publications',
        data: topDepts.map(d => d.publication_participations),
        backgroundColor: topDepts.map((_, idx) => topDeptColors[idx % topDeptColors.length]),
        borderRadius: 4
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      layout: {
        padding: { right: 80 }
      },
      plugins: { legend: { display: false } },
      scales: {
        x: {
          beginAtZero: true,
          grace: '15%',
          title: { display: true, text: 'Total Publications' }
        }
      }
    },
    plugins: [countLabelsPlugin]
  });
}

function renderDepartmentRankingChart(topDepts) {
  const ctx = document.getElementById('chart-dept-pubs-ranking');
  if (!ctx || !window.Chart) return;

  const colors = [
    '#194C70', '#173F60', '#25608A', '#3476A3', '#E7C65B',
    '#C8A63C', '#4A8BB6', '#66A0C7', '#2E5A78', '#7D97AC',
    '#1E5B85', '#9AB4CA', '#B5932C', '#3C6E91', '#5D8AA8'
  ];

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: topDepts.map(d => d.Department.replace('Department of ', '')),
      datasets: [{
        label: 'Publications',
        data: topDepts.map(d => d.publication_participations),
        backgroundColor: colors.slice(0, topDepts.length),
        borderRadius: 4
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      layout: {
        padding: { right: 90 }
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            afterLabel: function (context) {
              const d = topDepts[context.dataIndex];
              return `Institute: ${d.Institute}\nFractional Pubs: ${d.fractional_publications.toLocaleString()}\nTotal Citations: ${d.total_citations.toLocaleString()}\nh-index: ${d.h_index}`;
            }
          }
        }
      },
      scales: {
        x: {
          beginAtZero: true,
          grace: '15%',
          title: { display: true, text: 'Total Publications' }
        }
      }
    },
    plugins: [countLabelsPlugin]
  });
}

let departmentTableRows = [];
let currentDepartmentPage = 1;
const DEPT_PAGE_SIZE = 10;

function renderDepartmentTable(depts) {
  departmentTableRows = depts || [];
  currentDepartmentPage = 1;
  renderDepartmentTablePage();
}

function goToDepartmentPage(page) {
  const totalPages = Math.max(1, Math.ceil(departmentTableRows.length / DEPT_PAGE_SIZE));
  currentDepartmentPage = Math.min(Math.max(1, page), totalPages);
  renderDepartmentTablePage();
}

function resetDepartmentTable() {
  goToDepartmentPage(1);
}

function renderDepartmentTablePage() {
  const tbody = document.querySelector('#table-departments tbody');
  if (!tbody) return;
  tbody.innerHTML = '';

  const total = departmentTableRows.length;
  const startIdx = (currentDepartmentPage - 1) * DEPT_PAGE_SIZE;
  const pageRows = departmentTableRows.slice(startIdx, startIdx + DEPT_PAGE_SIZE);

  pageRows.forEach(d => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${d.Department}</strong></td>
      <td>${d.Institute}</td>
      <td>${d.publication_participations.toLocaleString()}</td>
      <td>${d.fractional_publications.toLocaleString()}</td>
      <td>${d.total_citations.toLocaleString()}</td>
      <td>${formatAvgCits(d.avg_citations)}</td>
      <td><span class="badge badge-maroon">${d.h_index}</span></td>
      <td>${d.percentage_of_bhu_pubs}%</td>
      <td>${d.percentage_of_bhu_cits}%</td>
    `;
    tbody.appendChild(tr);
  });

  renderTablePagination({
    infoId: 'dept-page-info',
    numbersId: 'dept-page-numbers',
    prevBtnId: 'dept-prev-btn',
    nextBtnId: 'dept-next-btn',
    page: currentDepartmentPage,
    total,
    limit: DEPT_PAGE_SIZE,
    onPageChange: goToDepartmentPage
  });
}

async function loadDepartmentProfile() {
  const deptName = document.getElementById('select-dept-profile').value;

  // If "All Departments" selected (empty value), reset the profile box and exit
  if (!deptName) {
    const box = document.getElementById('dept-profile-box');
    if (box) {
      box.style.display = 'none';
      // Reset all KPI cards to their default placeholder state
      const kpiParts = document.getElementById('dept-kpi-parts');
      const kpiFrac = document.getElementById('dept-kpi-frac');
      const kpiCits = document.getElementById('dept-kpi-cits');
      const kpiAvg = document.getElementById('dept-kpi-avg');
      const kpiH = document.getElementById('dept-kpi-h');
      const kpiCollab = document.getElementById('dept-kpi-collab');
      const kpiIntl = document.getElementById('dept-kpi-intl');
      if (kpiParts) kpiParts.textContent = '-';
      if (kpiFrac) kpiFrac.textContent = 'Fractional: -';
      if (kpiCits) kpiCits.textContent = '-';
      if (kpiAvg) kpiAvg.textContent = 'Average: -';
      if (kpiH) kpiH.textContent = '-';
      if (kpiCollab) kpiCollab.textContent = '-';
      if (kpiIntl) kpiIntl.textContent = 'Intl: -';
    }
    return;
  }

  try {
    const res = await fetch(`/api/department/${encodeURIComponent(deptName)}`);
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.error || !data.summary) return;

    const box = document.getElementById('dept-profile-box');
    box.style.display = 'block';

    const s = data.summary;
    document.getElementById('dept-kpi-parts').textContent = (Number(s.publication_participations) || 0).toLocaleString();
    document.getElementById('dept-kpi-frac').textContent = `Fractional: ${(Number(s.fractional_publications) || 0).toLocaleString()} pubs`;
    document.getElementById('dept-kpi-cits').textContent = (Number(s.total_citations) || 0).toLocaleString();
    document.getElementById('dept-kpi-avg').textContent = `Avg: ${formatAvgCits(s.avg_citations)} cits/pub`;
    document.getElementById('dept-kpi-h').textContent = s.h_index ?? 0;
    document.getElementById('dept-kpi-collab').textContent = (Number(s.interdepartmental_pubs) || 0).toLocaleString();
    document.getElementById('dept-kpi-intl').textContent = `Intl: ${(Number(s.international_pubs) || 0).toLocaleString()} pubs`;
  } catch (err) {
    console.error('Error loading dept profile:', err);
  }
}

function resetDepartmentProfile() {
  const sel = document.getElementById('select-dept-profile');
  if (sel) sel.value = '';
  loadDepartmentProfile();
}

// renderInstitutes replaced by year_wise_module
function renderDocumentTypes(docs) {
  const tbody = document.querySelector('#table-doc-types tbody');
  if (tbody) {
    const fragment = document.createDocumentFragment();
    docs.forEach(d => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td><strong>${escapeHtml(d.doc_type || 'Unspecified')}</strong></td>
        <td>${Number(d.total_pubs || 0).toLocaleString()}</td>
        <td>${d.percentage}%</td>
        <td>${Number(d.total_cits || 0).toLocaleString()}</td>
        <td>${formatAvgCits(d.avg_cits)}</td>
      `;
      fragment.appendChild(tr);
    });
    tbody.replaceChildren(fragment);
  }

  const ctx = document.getElementById('chart-doc-types');
  if (ctx && window.Chart) {
    if (charts.docTypes) {
      charts.docTypes.destroy();
    }
    const topDocs = docs.slice(0, 6);
    charts.docTypes = new Chart(ctx, {
      type: 'pie',
      data: {
        labels: topDocs.map(d => d.doc_type || 'Other'),
        datasets: [{
          data: topDocs.map(d => d.total_pubs),
          backgroundColor: ['#194C70', '#E7C65B', '#2B6A94', '#173F60', '#5A90B5', '#C8A63C']
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false
      }
    });
  }
}

function renderOpenAccessEvolution() {
  const ctxOA = document.getElementById('chart-oa-evolution')?.getContext('2d');
  if (!ctxOA || !window.Chart) return;
  if (charts['oa-evolution']) charts['oa-evolution'].destroy();

  const oaData = [
    { year: 2010, total: 955, oa: 219, pct: 22.9 },
    { year: 2011, total: 1128, oa: 248, pct: 22.0 },
    { year: 2012, total: 1170, oa: 292, pct: 25.0 },
    { year: 2013, total: 1257, oa: 358, pct: 28.5 },
    { year: 2014, total: 1378, oa: 365, pct: 26.5 },
    { year: 2015, total: 1389, oa: 405, pct: 29.2 },
    { year: 2016, total: 1440, oa: 437, pct: 30.3 },
    { year: 2017, total: 1439, oa: 418, pct: 29.0 },
    { year: 2018, total: 1555, oa: 462, pct: 29.7 },
    { year: 2019, total: 1674, oa: 515, pct: 30.8 },
    { year: 2020, total: 2011, oa: 683, pct: 34.0 },
    { year: 2021, total: 2340, oa: 859, pct: 36.7 },
    { year: 2022, total: 2911, oa: 1001, pct: 34.4 },
    { year: 2023, total: 2917, oa: 1141, pct: 39.1 },
    { year: 2024, total: 3208, oa: 1071, pct: 33.4 },
    { year: 2025, total: 3359, oa: 1103, pct: 32.8 },
    { year: 2026, total: 2976, oa: 1045, pct: 35.1 }
  ];

  charts['oa-evolution'] = new Chart(ctxOA, {
    data: {
      labels: oaData.map(d => d.year),
      datasets: [
        {
          type: 'line',
          label: 'Open Access Share (%)',
          data: oaData.map(d => d.pct),
          borderColor: '#C9A227',
          backgroundColor: '#E7C65B',
          yAxisID: 'y1',
          tension: 0.2,
          pointRadius: 3
        },
        {
          type: 'bar',
          label: 'Open Access Publications',
          data: oaData.map(d => d.oa),
          backgroundColor: '#194C70',
          borderRadius: 4,
          yAxisID: 'y'
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: 'top' },
        tooltip: {
          callbacks: {
            label: (item) => {
              if (item.dataset.yAxisID === 'y1') return ` OA Share: ${item.raw}%`;
              return ` OA Pubs: ${item.raw.toLocaleString()}`;
            }
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: 'Open Access Publications' }
        },
        y1: {
          beginAtZero: true,
          position: 'right',
          max: 50,
          grid: { drawOnChartArea: false },
          title: { display: true, text: 'Share (%)' },
          ticks: { callback: v => v + '%' }
        }
      }
    }
  });
}

function renderThreePeriods(periods) {
  // Deprecated: Three-period analysis removed per institutional specifications
}

function renderCitationAnalysis(data) {
  const tiers = data?.tiers || [];
  const topPubs = data?.top_publications || [];

  // Citation Tiers Bar
  const ctxTiers = document.getElementById('chart-cit-tiers');
  if (ctxTiers && window.Chart) {
    new Chart(ctxTiers, {
      type: 'bar',
      data: {
        labels: tiers.map(t => t.tier),
        datasets: [{
          label: 'Publications',
          data: tiers.map(t => t.pub_count),
          backgroundColor: '#0bc6bdff'
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } }
      }
    });
  }

  // Zero citation donut
  const ctxZero = document.getElementById('chart-zero-cit');
  if (ctxZero && window.Chart) {
    const zeroCount = tiers.find(t => t.tier.includes('0 Citations'))?.pub_count || 8994;
    const citedCount = 48676 - zeroCount;
    new Chart(ctxZero, {
      type: 'doughnut',
      data: {
        labels: ['Cited Publications (81.52%)', 'Zero-Citation Publications (18.48%)'],
        datasets: [{
          data: [citedCount, zeroCount],
          backgroundColor: ['#f38806ff', '#0bc6bdff']
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false
      }
    });
  }

  // Top Cited Publications Tables
  const tbodyTop = document.querySelector('#table-top-cits tbody');
  const tbodySuper = document.querySelector('#table-super-cits tbody');

  if (tbodyTop) {
    tbodyTop.innerHTML = '';
    topPubs.forEach(p => {
      const tr = document.createElement('tr');
      const doiLink = p.DOI ? `<a href="https://doi.org/${p.DOI}" target="_blank" style="color: #172B4D; text-decoration: underline;">${p.DOI}</a>` : '-';
      tr.innerHTML = `
        <td><strong style="color: #D97732; font-size: 0.875rem;">${p.Citations.toLocaleString()}</strong></td>
        <td><strong>${p.Title}</strong></td>
        <td style="max-width: 200px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;" title="${p.Authors}">${p.Authors}</td>
        <td><em>${p.Journal || '-'}</em></td>
        <td>${p.Year}</td>
        <td>${p.Departments || '-'}</td>
        <td>${doiLink}</td>
      `;
      tbodyTop.appendChild(tr);
    });
  }

  if (tbodySuper) {
    tbodySuper.innerHTML = '';
    topPubs.filter(p => p.Citations >= 500).forEach(p => {
      const tr = document.createElement('tr');
      const doiLink = p.DOI ? `<a href="https://doi.org/${p.DOI}" target="_blank" style="color: #172B4D; text-decoration: underline;">${p.DOI}</a>` : '-';
      tr.innerHTML = `
        <td><strong style="color: #D97732; font-size: 0.875rem;">${p.Citations.toLocaleString()}</strong></td>
        <td><strong>${p.Title}</strong></td>
        <td style="max-width: 200px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;" title="${p.Authors}">${p.Authors}</td>
        <td><em>${p.Journal || '-'}</em></td>
        <td>${p.Year}</td>
        <td>${p.Departments || '-'}</td>
        <td>${doiLink}</td>
      `;
      tbodySuper.appendChild(tr);
    });
  }
}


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
        font: { size: 12, color: '#263238', face: 'system-ui, sans-serif' },
        borderWidth: 1.5,
        shadow: true
      },
      edges: {
        color: { color: '#E2E6EC', highlight: '#D97732', hover: '#D97732' },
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
    networkInstance.on('selectNode', function (params) {
      if (params.nodes && params.nodes.length > 0) {
        const selectedDept = params.nodes[0];
        showDepartmentCollaborationProfile(selectedDept);
        highlightNodeAndNeighbors(selectedDept);
      }
    });

    // Deselect interaction
    networkInstance.on('deselectNode', function () {
      resetNetworkHighlighting();
      resetDepartmentProfileBox();
    });

    // Edge selection interaction
    networkInstance.on('selectEdge', function (params) {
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
      networkEdgesDataSet.update({ id: edge.id, color: { color: '#D97732', opacity: 1.0 }, width: Math.max(2, (edge.value || 1) * 1.5) });
    } else {
      networkEdgesDataSet.update({ id: edge.id, color: { color: '#E2E6EC', opacity: 0.1 } });
    }
  });
}

function resetNetworkHighlighting() {
  if (!networkNodesDataSet || !networkEdgesDataSet) return;
  networkNodesDataSet.forEach(node => {
    networkNodesDataSet.update({ id: node.id, opacity: 1.0 });
  });
  networkEdgesDataSet.forEach(edge => {
    networkEdgesDataSet.update({ id: edge.id, color: { color: '#E2E6EC' }, width: edge.value || 1 });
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
        const doiLink = p.DOI ? `<a href="https://doi.org/${p.DOI}" target="_blank" style="color: #172B4D; text-decoration: underline;">DOI</a>` : '-';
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
        <td><button class="btn btn-outline" style="padding: 3px 8px; font-size: 0.6875rem;" onclick="openEdgeCollaborationModal('${p.Department_1.replace(/'/g, "\'")}', '${p.Department_2.replace(/'/g, "\'")}')">View Papers</button></td>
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
      const subjTotal = document.getElementById('kpi-subj-total');
      if (subjTotal) subjTotal.textContent = data.summary.total_subject_areas || 25;
      const subjTop = document.getElementById('kpi-subj-top');
      if (subjTop) subjTop.textContent = data.summary.top_subject || '';
      const subjTopPubs = document.getElementById('kpi-subj-top-pubs');
      if (subjTopPubs) subjTopPubs.textContent = `${(data.summary.top_subject_pubs || 0).toLocaleString()} Publications`;
    }

    // Chart 1: Subject Area Ranking (Top 12)
    renderSubjectRankingChart(allSubjectsData.slice(0, 12));

    // Chart 2: Subject Area Citation Impact
    renderSubjectImpactChart(allSubjectsData.slice(0, 10));

    // Chart 3: Subject Area Annual Trends
    renderSubjectTrendsChart(allSubjectsData.slice(0, 6));

    // Directory Table (rendered immediately)
    renderSubjectsTable(allSubjectsData);

    // Matrix / Department distribution
    try {
      const matrixRes = await fetch('/api/subjects/matrix');
      allSubjectMatrix = await matrixRes.json();
      renderSubjectMatrixChart(allSubjectMatrix);
    } catch (mErr) {
      console.error('Error loading subject matrix:', mErr);
    }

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
        backgroundColor: '#172B4D',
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
          backgroundColor: '#D97732',
          yAxisID: 'y'
        },
        {
          label: 'Avg Citations / Pub',
          data: avgCitations,
          type: 'line',
          borderColor: '#263F68',
          backgroundColor: '#263F68',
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

  const colors = ['#172B4D', '#263F68', '#D97732', '#406BC7', '#E59866', '#1E7E4B'];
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

  // Find top subjects and top departments
  const subjectTotals = {};
  const deptTotals = {};
  matrixData.forEach(item => {
    if (item.subject_area && item.department) {
      subjectTotals[item.subject_area] = (subjectTotals[item.subject_area] || 0) + (item.publications || 0);
      deptTotals[item.department] = (deptTotals[item.department] || 0) + (item.publications || 0);
    }
  });

  const topSubjects = Object.keys(subjectTotals)
    .sort((a, b) => subjectTotals[b] - subjectTotals[a])
    .slice(0, 7);

  const topDepts = Object.keys(deptTotals)
    .sort((a, b) => deptTotals[b] - deptTotals[a])
    .slice(0, 5);

  const colors = ['#2d959eff', '#a627a6ff', '#D97732', '#406BC7', '#c35d5dff'];

  const datasets = topDepts.map((dept, idx) => {
    return {
      label: dept.replace('Department of ', ''),
      data: topSubjects.map(sub => {
        const match = matrixData.find(m => m.subject_area === sub && m.department === dept);
        return match ? match.publications : 0;
      }),
      backgroundColor: colors[idx % colors.length]
    };
  });

  const labels = topSubjects.map(s => s.length > 20 ? s.substring(0, 18) + '...' : s);

  charts['subject-matrix'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: datasets
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { stacked: true },
        y: { stacked: true, beginAtZero: true, title: { display: true, text: 'Publications' } }
      },
      plugins: {
        legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 11 } } },
        tooltip: {
          callbacks: {
            title: (items) => topSubjects[items[0].dataIndex]
          }
        }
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
      <td><button class="btn btn-outline" style="padding: 4px 8px; font-size: 0.6875rem;" onclick="openSubjectPublicationsModal('${s.subject_area.replace(/'/g, "\'")}')">View Publications</button></td>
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

    // Chart 4: Mature and Stabilizing Research Themes
    const matureThemes = allDomainThemes.mature_stabilizing_themes || allDomainThemes.declining_themes || [];
    renderDecliningThemesChart(matureThemes.slice(0, 8));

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
  const colors = ['#172B4D', '#530246ff', '#D97732', '#406BC7', '#E59866', '#1E7E4B', '#687385', '#BF6223'];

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
          backgroundColor: '#D97732',
          yAxisID: 'y'
        },
        {
          label: 'Avg Citations / Pub',
          data: avgCits,
          type: 'line',
          borderColor: '#172B4D',
          backgroundColor: '#172B4D',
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
        backgroundColor: '#015f2dc2',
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
        backgroundColor: '#687385',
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
    pill.innerHTML = `<span>${k.keyword}</span> <span style="background: #D97732; color: #fff; border-radius: 10px; padding: 1px 6px; font-size: 0.625rem;">${k.count.toLocaleString()}</span>`;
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
      <td><button class="btn btn-outline" style="padding: 4px 8px; font-size: 0.6875rem;" onclick="openDomainPublicationsModal('${d.domain.replace(/'/g, "\'")}')">View Publications</button></td>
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
    const doiLink = p.DOI ? `<a href="https://doi.org/${p.DOI}" target="_blank" style="color: #172B4D; text-decoration: underline;">DOI</a>` : '-';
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


function renderAdvancedScientometrics(data) {
  // Deprecated: Advanced scientometrics merged into primary institutional views
}

// Researcher Directory Pagination
// loadResearchers replaced by year_wise_module

function prevResearcherPage() {
  if (currentResearcherPage > 1) loadResearchers(currentResearcherPage - 1);
}

function nextResearcherPage() {
  if (currentResearcherPage < totalResearcherPages) loadResearchers(currentResearcherPage + 1);
}

async function viewResearcherModal(authorId) {
  try {
    const res = await fetch(`/api/researcher/${encodeURIComponent(authorId)}`);
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.error || !data.profile) {
      throw new Error(data.error || `Request failed with status ${res.status}`);
    }

    const p = data.profile;
    document.getElementById('modal-res-name').textContent = p.Formatted_Full_Name || p.Author_Full_Name || p.Author_Name || 'Researcher';
    document.getElementById('modal-res-dept').textContent = `${p.Primary_Department || '—'} | ${p.Primary_Institute || '—'} | Scopus ID: ${p.Author_ID || '—'}`;
    document.getElementById('modal-res-pubs').textContent = (Number(p.Total_Publications) || 0).toLocaleString();
    document.getElementById('modal-res-cits').textContent = (Number(p.Total_Citations) || 0).toLocaleString();
    document.getElementById('modal-res-h').textContent = p.H_Index ?? 0;
    document.getElementById('modal-res-g').textContent = p.G_Index ?? 0;

    const tbody = document.querySelector('#modal-res-pub-table tbody');
    tbody.innerHTML = '';
    const publications = Array.isArray(data.publications) ? data.publications : [];
    if (publications.length === 0) {
      tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; padding: 16px; color: var(--bhu-text-muted);">No publications found for this researcher.</td></tr>';
    } else {
      publications.forEach(pub => {
        const tr = document.createElement('tr');
        const doiLink = pub.DOI
          ? `<a href="https://doi.org/${encodeURIComponent(pub.DOI)}" target="_blank" rel="noopener noreferrer" style="color: #172B4D;">DOI</a>`
          : '-';
        tr.innerHTML = `
          <td>${escapeHtml(pub.Year ?? '-')}</td>
          <td><strong>${(Number(pub.Citations) || 0).toLocaleString()}</strong></td>
          <td>${escapeHtml(pub.Title || '-')}</td>
          <td><em>${escapeHtml(pub.Journal || '-')}</em></td>
          <td>${doiLink}</td>
        `;
        tbody.appendChild(tr);
      });
    }

    document.getElementById('modal-researcher').style.display = 'flex';
  } catch (err) {
    console.error('Error loading researcher modal:', err);
  }
}

function closeResearcherModal() {
  document.getElementById('modal-researcher').style.display = 'none';
}

// Data Explorer Pagination & Query
let totalExplorerPages = 1;

async function loadExplorerPublications(page = 1) {
  currentExplorerPage = Math.max(1, Number(page) || 1);
  const search = document.getElementById('exp-search')?.value || '';
  const dept = document.getElementById('exp-dept')?.value || '';
  const inst = document.getElementById('exp-inst')?.value || '';
  const docType = document.getElementById('exp-doctype')?.value || '';
  const minCit = document.getElementById('exp-min-cit')?.value || 0;
  const dup = document.getElementById('exp-dup')?.value || 'unique';

  const queryParams = `page=${currentExplorerPage}&limit=20&search=${encodeURIComponent(search)}&department=${encodeURIComponent(dept)}&institute=${encodeURIComponent(inst)}&doc_type=${encodeURIComponent(docType)}&min_citations=${minCit}&dup_filter=${dup}`;

  // Update export button href
  const expBtn = document.getElementById('btn-export-csv');
  if (expBtn) expBtn.href = `/api/export/csv?${queryParams}`;

  try {
    const res = await fetch(`/api/publications?${queryParams}`);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);

    const total = Number(data.total) || 0;
    const limit = Number(data.limit) || 20;
    totalExplorerPages = Math.max(1, Math.ceil(total / limit));

    const countEl = document.getElementById('exp-result-count');
    if (countEl) countEl.textContent = `Matching Records: ${total.toLocaleString()} publications`;

    const tbody = document.querySelector('#table-explorer tbody');
    if (!tbody) return;
    tbody.innerHTML = '';

    const publications = Array.isArray(data.publications) ? data.publications : [];
    if (publications.length === 0) {
      tbody.innerHTML = '<tr><td colspan="9" style="text-align: center; padding: 20px; color: var(--bhu-text-muted);">No publications match the selected filters.</td></tr>';
    } else {
      publications.forEach(p => {
        const tr = document.createElement('tr');
        const doiLink = p.DOI
          ? `<a href="https://doi.org/${encodeURIComponent(p.DOI)}" target="_blank" rel="noopener noreferrer" style="color: #172B4D;">${escapeHtml(p.DOI)}</a>`
          : '-';
        tr.innerHTML = `
          <td><code>${escapeHtml(p.Original_Record_ID)}</code></td>
          <td><strong>${escapeHtml(p.Title || '-')}</strong></td>
          <td style="max-width: 180px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;" title="${escapeHtml(p.Authors || '')}">${escapeHtml(p.Authors || '-')}</td>
          <td><em>${escapeHtml(p.Journal || '-')}</em></td>
          <td>${escapeHtml(p.Year ?? '-')}</td>
          <td><strong style="color: #194C70;">${(Number(p.Citations) || 0).toLocaleString()}</strong></td>
          <td><small>${escapeHtml(p.Departments || '-')}</small></td>
          <td><span class="badge badge-maroon">${escapeHtml(p.Document_Type || '-')}</span></td>
          <td>${doiLink}</td>
        `;
        tbody.appendChild(tr);
      });
    }

    const pageInfoEl = document.getElementById('exp-page-info');
    if (pageInfoEl) pageInfoEl.textContent = `Showing page ${currentExplorerPage} of ${totalExplorerPages.toLocaleString()} (${total.toLocaleString()} total records)`;
    const prevBtn = document.getElementById('exp-prev-btn');
    if (prevBtn) prevBtn.disabled = (currentExplorerPage <= 1);
    const nextBtn = document.getElementById('exp-next-btn');
    if (nextBtn) nextBtn.disabled = (currentExplorerPage >= totalExplorerPages);
  } catch (err) {
    console.error('Error loading explorer publications:', err);
  }
}

function prevExplorerPage() {
  if (currentExplorerPage > 1) loadExplorerPublications(currentExplorerPage - 1);
}

function nextExplorerPage() {
  if (currentExplorerPage < totalExplorerPages) loadExplorerPublications(currentExplorerPage + 1);
}

// ==========================================
// INTERNATIONAL RESEARCH COLLABORATION MODULE
// ==========================================
let intlNetworkInstance = null;
let allCountriesData = [];

async function loadInternationalData() {
  try {
    // 1. Summary KPIs
    const sumRes = await fetch('/api/international/summary');
    const summary = await sumRes.json();
    if (summary) {
      const cntEl = document.getElementById('intl-total-countries');
      if (cntEl) cntEl.textContent = Number(summary.total_countries || summary.total_collaborating_countries || 92).toLocaleString();
      const pubEl = document.getElementById('intl-total-pubs');
      if (pubEl) pubEl.textContent = Number(summary.total_international_publications || 8916).toLocaleString();
      const citEl = document.getElementById('intl-total-citations');
      if (citEl) citEl.textContent = Number(summary.total_citations || 286220).toLocaleString();
      const partEl = document.getElementById('intl-top-partner');
      if (partEl) {
        partEl.textContent = summary.top_collaborating_country?.country || 'United States';
      }
    }

    // 2. Regions Analysis
    const regRes = await fetch('/api/international/regions');
    const regions = await regRes.json();
    renderInternationalRegions(regions);

    // 3. Countries Directory & Ranking Charts
    const cntRes = await fetch('/api/international/countries');
    allCountriesData = await cntRes.json();
    renderInternationalTopCharts(allCountriesData);
    renderCountryTable(allCountriesData);

    // 4. Global Network
    loadInternationalNetwork();
  } catch (err) {
    console.error('Error loading international collaboration data:', err);
  }
}

function renderInternationalRegions(regions) {
  // 1. Continental Publications Share (Doughnut)
  const ctxPubs = document.getElementById('chart-intl-regions-pubs');
  if (ctxPubs && regions && regions.length > 0) {
    if (charts['intl-regions-pubs']) charts['intl-regions-pubs'].destroy();
    charts['intl-regions-pubs'] = new Chart(ctxPubs, {
      type: 'doughnut',
      data: {
        labels: regions.map(r => r.region),
        datasets: [{
          data: regions.map(r => r.collaborative_publications || r.publications),
          backgroundColor: [
            '#194C70', // Primary Navy
            '#2B6A94', // Slate Navy
            '#E7C65B', // Golden Yellow
            '#173F60', // Dark Navy
            '#5A90B5', // Muted Blue
            '#C8A63C'  // Deep Gold
          ],
          borderWidth: 2,
          borderColor: '#ffffff'
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: 'right' },
          tooltip: {
            callbacks: {
              label: (ctx) => ` ${ctx.label}: ${Number(ctx.raw).toLocaleString()} publications`
            }
          }
        }
      }
    });
  }

  // 2. Continental Citations & Avg Citations (Grouped Bar)
  const ctxCits = document.getElementById('chart-intl-regions-cits');
  if (ctxCits && regions && regions.length > 0) {
    if (charts['intl-regions-cits']) charts['intl-regions-cits'].destroy();
    charts['intl-regions-cits'] = new Chart(ctxCits, {
      type: 'bar',
      data: {
        labels: regions.map(r => r.region),
        datasets: [
          {
            label: 'Total Citations',
            data: regions.map(r => r.total_citations || r.citations),
            backgroundColor: '#194C70',
            yAxisID: 'y'
          },
          {
            label: 'Avg Citations / Pub',
            data: regions.map(r => r.average_citations || r.avg_citations),
            backgroundColor: '#E7C65B',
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
            title: { display: true, text: 'Total Citations' },
            grid: { color: '#E2E6EC' }
          },
          y1: {
            type: 'linear',
            position: 'right',
            title: { display: true, text: 'Avg Citations per Paper' },
            grid: { drawOnChartArea: false }
          }
        }
      }
    });
  }
}

function renderInternationalTopCharts(countries) {
  if (!countries || countries.length === 0) return;

  // Top 15 Countries by Publications with count labels plugin
  const topPubs = [...countries].sort((a, b) => (b.collaborative_publications || b.publications || 0) - (a.collaborative_publications || a.publications || 0)).slice(0, 15);
  const ctxPubs = document.getElementById('chart-intl-top-countries');
  if (ctxPubs) {
    if (charts['intl-top-countries']) charts['intl-top-countries'].destroy();
    charts['intl-top-countries'] = new Chart(ctxPubs, {
      type: 'bar',
      data: {
        labels: topPubs.map(c => c.country),
        datasets: [{
          label: 'Collaborative Publications',
          data: topPubs.map(c => c.collaborative_publications || c.publications),
          backgroundColor: topPubs.map((_, idx) => {
            // Gradient from dark navy (#173F60) to slate navy (#5A90B5) across 15 steps
            const ratio = idx / Math.max(topPubs.length - 1, 1);
            const r = Math.round(23 + (90 - 23) * ratio);
            const g = Math.round(63 + (144 - 63) * ratio);
            const b = Math.round(96 + (181 - 96) * ratio);
            return `rgb(${r},${g},${b})`;
          }),
          borderRadius: 4
        }]
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          countLabelsPlugin: { color: '#194C70' }
        },
        scales: {
          x: {
            grace: '15%',
            title: { display: true, text: 'Publications' },
            grid: { color: '#DCE3EB' }
          }
        }
      },
      plugins: [countLabelsPlugin]
    });
  }

  // Top 15 Countries by Citations
  const topCits = [...countries].sort((a, b) => (b.total_citations || b.citations || 0) - (a.total_citations || a.citations || 0)).slice(0, 15);
  const ctxCits = document.getElementById('chart-intl-top-citations');
  if (ctxCits) {
    if (charts['intl-top-citations']) charts['intl-top-citations'].destroy();
    charts['intl-top-citations'] = new Chart(ctxCits, {
      type: 'bar',
      data: {
        labels: topCits.map(c => c.country),
        datasets: [{
          label: 'Total Citations',
          data: topCits.map(c => c.total_citations || c.citations),
          backgroundColor: topCits.map((_, idx) => {
            // Gradient from deep gold (#9E7D1D) to BHU golden yellow (#E7C65B) across 15 steps
            const ratio = idx / Math.max(topCits.length - 1, 1);
            const r = Math.round(158 + (231 - 158) * ratio);
            const g = Math.round(125 + (198 - 125) * ratio);
            const b = Math.round(29 + (91 - 29) * ratio);
            return `rgb(${r},${g},${b})`;
          }),
          borderRadius: 4
        }]
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false }
        },
        scales: {
          x: {
            grace: '10%',
            title: { display: true, text: 'Citations' },
            grid: { color: '#DCE3EB' }
          }
        }
      }
    });
  }
}

let countryTableRows = [];
let currentCountryPage = 1;
const COUNTRY_PAGE_SIZE = 10;

function renderCountryTable(countries) {
  countryTableRows = countries || [];
  currentCountryPage = 1;
  renderCountryTablePage();
}

function goToCountryPage(page) {
  const totalPages = Math.max(1, Math.ceil(countryTableRows.length / COUNTRY_PAGE_SIZE));
  currentCountryPage = Math.min(Math.max(1, page), totalPages);
  renderCountryTablePage();
}

function renderCountryTablePage() {
  const tbody = document.querySelector('#table-intl-countries tbody');
  if (!tbody) return;
  tbody.innerHTML = '';

  const total = countryTableRows.length;
  const startIdx = (currentCountryPage - 1) * COUNTRY_PAGE_SIZE;
  const pageRows = countryTableRows.slice(startIdx, startIdx + COUNTRY_PAGE_SIZE);

  if (pageRows.length === 0) {
    tbody.innerHTML = '<tr><td colspan="11" style="text-align: center; padding: 20px; color: var(--bhu-text-muted);">No collaborating countries match the selected filters.</td></tr>';
  } else {
    pageRows.forEach(c => {
      const tr = document.createElement('tr');
      const pubs = c.collaborative_publications ?? c.publications ?? 0;
      const cits = c.total_citations ?? c.citations ?? 0;
      const avgCits = c.average_citations ?? c.avg_citations ?? (pubs > 0 ? (cits / pubs) : 0);
      const pct = c.percentage_contribution ?? c.pct_share ?? 0;
      const instCount = c.distinct_institutions ?? c.institutions_count ?? 1;
      const code = c.code || c.iso3 || '-';
      tr.innerHTML = `
        <td><strong>${escapeHtml(c.country)}</strong></td>
        <td><code>${escapeHtml(code)}</code></td>
        <td><span class="badge badge-blue">${escapeHtml(c.region || 'Other')}</span></td>
        <td><strong style="color: #194C70;">${Number(pubs).toLocaleString()}</strong></td>
        <td>${Number(pct).toFixed(2)}%</td>
        <td><strong>${Number(cits).toLocaleString()}</strong></td>
        <td>${Number(avgCits).toFixed(2)}</td>
        <td>${Number(instCount).toLocaleString()}</td>
        <td>${escapeHtml(c.first_year || '-')}</td>
        <td>${escapeHtml(c.latest_year || '-')}</td>
        <td>
          <button type="button" class="btn btn-outline" style="padding: 3px 8px; font-size: 0.6875rem;">View Pubs</button>
        </td>
      `;
      const btn = tr.querySelector('button');
      if (btn) btn.addEventListener('click', () => openCollabPublicationsModal('country', c.country));
      tbody.appendChild(tr);
    });
  }

  renderTablePagination({
    infoId: 'intl-page-info',
    numbersId: 'intl-page-numbers',
    prevBtnId: 'intl-prev-btn',
    nextBtnId: 'intl-next-btn',
    page: currentCountryPage,
    total,
    limit: COUNTRY_PAGE_SIZE,
    onPageChange: goToCountryPage
  });
}

function filterCountryTable() {
  const search = (document.getElementById('intl-search')?.value || '').toLowerCase().trim();
  const region = document.getElementById('intl-region-filter')?.value || '';
  const sort = document.getElementById('intl-sort')?.value || 'publications';

  let filtered = allCountriesData.filter(c => {
    const code = c.code || c.iso3 || '';
    const matchSearch = !search || c.country.toLowerCase().includes(search) || code.toLowerCase().includes(search);
    const matchRegion = !region || c.region === region;
    return matchSearch && matchRegion;
  });

  if (sort === 'publications') filtered.sort((a, b) => (b.collaborative_publications || b.publications || 0) - (a.collaborative_publications || a.publications || 0));
  else if (sort === 'citations') filtered.sort((a, b) => (b.total_citations || b.citations || 0) - (a.total_citations || a.citations || 0));
  else if (sort === 'avg_citations') filtered.sort((a, b) => (b.average_citations || b.avg_citations || 0) - (a.average_citations || a.avg_citations || 0));
  else if (sort === 'institutions') filtered.sort((a, b) => (b.distinct_institutions || b.institutions_count || 0) - (a.distinct_institutions || a.institutions_count || 0));

  renderCountryTable(filtered);
}

function resetCountryFilters() {
  if (document.getElementById('intl-search')) document.getElementById('intl-search').value = '';
  if (document.getElementById('intl-region-filter')) document.getElementById('intl-region-filter').value = '';
  if (document.getElementById('intl-sort')) document.getElementById('intl-sort').value = 'publications';
  filterCountryTable();
}

async function loadInternationalNetwork() {
  try {
    const res = await fetch('/api/international/network');
    const netData = await res.json();
    const container = document.getElementById('intl-network-container');
    if (!container || !window.vis) return;

    // Convert HTML string titles to HTML DOM elements so Vis.js renders bold tags and line breaks
    const processedNodes = (netData.nodes || []).map(node => {
      if (node.title && typeof node.title === 'string') {
        const el = document.createElement('div');
        el.innerHTML = node.title;
        return { ...node, title: el };
      }
      return node;
    });

    const data = {
      nodes: new vis.DataSet(processedNodes),
      edges: new vis.DataSet(netData.edges)
    };

    const options = {
      nodes: {
        shape: 'dot',
        font: { size: 12, color: '#263238', face: 'system-ui' }
      },
      edges: {
        color: { color: '#E2E6EC', highlight: '#D97732', hover: '#D97732' },
        smooth: { type: 'continuous' }
      },
      physics: {
        stabilization: { iterations: 100 },
        barnesHut: { gravitationalConstant: -3500, centralGravity: 0.35, springLength: 120 }
      },
      interaction: { hover: true, tooltipDelay: 100 }
    };

    intlNetworkInstance = new vis.Network(container, data, options);

    // Double-click on a country node opens its publications
    intlNetworkInstance.on('doubleClick', (params) => {
      if (params.nodes && params.nodes.length > 0) {
        const nodeId = params.nodes[0];
        if (nodeId !== 'BHU') {
          openCollabPublicationsModal('country', nodeId);
        }
      }
    });
  } catch (err) {
    console.error('Error loading international network:', err);
  }
}

function fitIntlNetwork() {
  if (!intlNetworkInstance) return;
  if (typeof intlNetworkInstance.unselectAll === 'function') {
    intlNetworkInstance.unselectAll();
  }
  intlNetworkInstance.fit({
    animation: { duration: 300, easingFunction: 'easeInOutQuad' }
  });
}


// ==========================================
// INDIAN UNIVERSITY COLLABORATION MODULE
// ==========================================
let indNetworkInstance = null;
let currentIndianPage = 1;
let totalIndianPages = 1;

async function loadIndianCollaborationData() {
  try {
    // 1. Indian Summary KPIs
    const sumRes = await fetch('/api/indian/summary');
    if (sumRes.ok) {
      const summary = await sumRes.json();
      if (summary) {
        const instEl = document.getElementById('ind-total-inst');
        if (instEl) instEl.textContent = Number(summary.total_institutions || summary.total_collaborating_institutions || 8003).toLocaleString();
        const pubEl = document.getElementById('ind-total-pubs');
        if (pubEl) pubEl.textContent = Number(summary.total_indian_collaborative_publications || summary.total_collaborative_publications || 18140).toLocaleString();
      }
    }

    // 2. Types & Sectors
    const typeRes = await fetch('/api/indian/types');
    if (typeRes.ok) {
      const types = await typeRes.json();
      renderIndianTypesChart(types);
    }

    // 3. States
    const stateRes = await fetch('/api/indian/states');
    if (stateRes.ok) {
      const states = await stateRes.json();
      renderIndianStatesChart(states.slice(0, 10));
      populateIndianStateDropdown(states);
    }

    // 4. Top 20 Universities Chart with count labels
    const instRes = await fetch('/api/indian/institutions?limit=20');
    if (instRes.ok) {
      const instData = await instRes.json();
      renderTopIndianInstitutionsChart(instData.institutions || []);
    }

    // 5. Paginated Directory
    filterIndianTable(1);

    // 6. Network
    loadIndianNetwork();
  } catch (err) {
    console.error('Error loading Indian collaboration data:', err);
  }
}

function renderIndianTypesChart(types) {
  const ctx = document.getElementById('chart-ind-types');
  if (!ctx || !types || types.length === 0) return;

  if (charts['ind-types']) charts['ind-types'].destroy();
  charts['ind-types'] = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: types.map(t => t.type),
      datasets: [{
        data: types.map(t => t.collaborative_publications || t.publications || t.count),
        backgroundColor: [
          '#194C70', // University – primary navy
          '#2B6A94', // IIT – slate blue
          '#E7C65B', // CSIR – golden yellow
          '#173F60', // AIIMS/Medical – dark navy
          '#4A8BB6', // Agriculture – medium steel blue
          '#C8A63C', // Other Govt – deep gold
          '#66A0C7', // Private – soft blue
          '#9E7D1D', // Research Institute – antique gold
          '#65717D'  // Other – muted slate
        ],
        borderWidth: 2,
        borderColor: '#ffffff'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: window.innerWidth <= 640 ? 'bottom' : 'right' },
        tooltip: {
          callbacks: {
            label: (ctx) => ` ${ctx.label}: ${Number(ctx.raw).toLocaleString()} publications`
          }
        }
      }
    }
  });
}

function renderIndianStatesChart(states) {
  const ctx = document.getElementById('chart-ind-states');
  if (!ctx || !states || states.length === 0) return;

  // 10-colour palette — geographically inspired, clearly distinct
  const STATE_COLORS = [
    '#194C70', '#173F60', '#25608A', '#3476A3', '#E7C65B',
    '#C8A63C', '#4A8BB6', '#66A0C7', '#2E5A78', '#7D97AC',
  ];

  if (charts['ind-states']) charts['ind-states'].destroy();
  charts['ind-states'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: states.map(s => s.state),
      datasets: [{
        label: 'Collaborative Publications',
        data: states.map(s => s.collaborative_publications || s.publications),
        backgroundColor: states.map((_, idx) => STATE_COLORS[idx % STATE_COLORS.length]),
        borderRadius: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false }
      },
      scales: {
        y: {
          title: { display: true, text: 'Publications' },
          grid: { color: '#E2E6EC' }
        }
      }
    }
  });
}

function populateIndianStateDropdown(states) {
  const sel = document.getElementById('ind-state-filter');
  if (!sel || !states) return;
  sel.innerHTML = '<option value="">All States</option>';
  states.forEach(s => {
    const opt = document.createElement('option');
    opt.value = s.state;
    const pubs = s.collaborative_publications || s.publications || 0;
    opt.textContent = `${s.state} (${Number(pubs).toLocaleString()})`;
    sel.appendChild(opt);
  });
}

function renderTopIndianInstitutionsChart(institutions) {
  const ctx = document.getElementById('chart-ind-top-institutions');
  if (!ctx || !institutions || institutions.length === 0) return;

  // 20-colour palette — distinct, professional, BHU-complementary
  const TOP20_COLORS = [
    '#194C70', '#173F60', '#225982', '#2B6A94', '#3476A3',
    '#4383AF', '#5491BA', '#67A0C6', '#7BAECF', '#92BCD8',
    '#E7C65B', '#DABA4D', '#C8A63C', '#B6942F', '#9E7D1D',
    '#2E5A78', '#3F6F91', '#537E9C', '#65717D', '#7D97AC'
  ];

  if (charts['ind-top-institutions']) charts['ind-top-institutions'].destroy();
  charts['ind-top-institutions'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: institutions.map(i => i.institution_name),
      datasets: [{
        label: 'Collaborative Publications',
        data: institutions.map(i => i.collaborative_publications || i.publications),
        backgroundColor: institutions.map((_, idx) => TOP20_COLORS[idx % TOP20_COLORS.length]),
        borderRadius: 4
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      layout: {
        padding: { left: 8, right: 55 }
      },
      plugins: {
        legend: { display: false },
        countLabelsPlugin: { color: '#000000ff' }
      },
      scales: {
        x: {
          grace: '15%',
          title: { display: true, text: 'Joint Publications with BHU' },
          grid: { color: '#E2E6EC' }
        },
        y: {
          ticks: {
            autoSkip: false,
            font: { size: 11 }
          }
        }
      }
    },
    plugins: [countLabelsPlugin]
  });
}

async function filterIndianTable(page = 1) {
  currentIndianPage = Math.max(1, Number(page) || 1);
  const search = document.getElementById('ind-search')?.value || '';
  const type = document.getElementById('ind-type-filter')?.value || '';
  const state = document.getElementById('ind-state-filter')?.value || '';
  const sort = document.getElementById('ind-sort')?.value || 'publications';

  const queryParams = `page=${currentIndianPage}&limit=10&search=${encodeURIComponent(search)}&type=${encodeURIComponent(type)}&state=${encodeURIComponent(state)}&sort_by=${encodeURIComponent(sort)}`;

  const tbody = document.querySelector('#table-ind-institutions tbody');
  try {
    const res = await fetch(`/api/indian/institutions?${queryParams}`);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);

    if (!tbody) return;
    tbody.innerHTML = '';

    const instList = data?.institutions || (Array.isArray(data) ? data : []);
    const total = Number(data.total) || 0;
    const limit = Number(data.limit) || 10;
    totalIndianPages = Math.max(1, Math.ceil(total / limit));

    if (instList.length === 0) {
      tbody.innerHTML = '<tr><td colspan="10" style="text-align: center; padding: 20px; color: var(--bhu-text-muted);">No collaborating Indian institutions match the selected filters.</td></tr>';
    } else {
      instList.forEach(inst => {
        const tr = document.createElement('tr');
        const itype = inst.institution_type || 'Other';
        const badgeClass = itype.includes('IIT') ? 'badge-gold' :
          itype.includes('Medical') || itype.includes('AIIMS') ? 'badge-maroon' :
            itype.includes('CSIR') ? 'badge-green' : 'badge-blue';
        const pubs = inst.collaborative_publications ?? inst.publications ?? 0;
        const cits = inst.total_citations ?? inst.citations ?? 0;
        const avgCits = inst.average_citations ?? inst.avg_citations ?? (pubs > 0 ? (cits / pubs) : 0);
        tr.innerHTML = `
          <td><strong>${escapeHtml(inst.institution_name)}</strong></td>
          <td><span class="badge ${badgeClass}">${escapeHtml(itype)}</span></td>
          <td>${escapeHtml(inst.state || '-')}</td>
          <td>${escapeHtml(inst.city || '-')}</td>
          <td><strong style="color: #194C70;">${Number(pubs).toLocaleString()}</strong></td>
          <td><strong>${Number(cits).toLocaleString()}</strong></td>
          <td>${Number(avgCits).toFixed(2)}</td>
          <td>${escapeHtml(inst.first_year || '-')}</td>
          <td>${escapeHtml(inst.latest_year || '-')}</td>
          <td>
            <button type="button" class="btn btn-outline" style="padding: 3px 8px; font-size: 0.6875rem;">View Pubs</button>
          </td>
        `;
        const btn = tr.querySelector('button');
        if (btn) btn.addEventListener('click', () => openCollabPublicationsModal('institution', inst.institution_name));
        tbody.appendChild(tr);
      });
    }

    renderTablePagination({
      infoId: 'ind-page-info',
      numbersId: 'ind-page-numbers',
      prevBtnId: 'ind-prev-btn',
      nextBtnId: 'ind-next-btn',
      page: currentIndianPage,
      total,
      limit,
      onPageChange: filterIndianTable
    });
  } catch (err) {
    console.error('Error loading Indian institutions table:', err);
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="10" style="text-align: center; padding: 20px; color: #b91c1c;">Unable to load Indian institutions (${escapeHtml(err.message || 'Network error')}). <button type="button" class="btn btn-outline" style="margin-left: 8px; padding: 3px 10px; font-size: 0.75rem;" onclick="filterIndianTable(${currentIndianPage})">Retry</button></td></tr>`;
    }
  }
}

function prevIndianPage() {
  if (currentIndianPage > 1) filterIndianTable(currentIndianPage - 1);
}

function nextIndianPage() {
  if (currentIndianPage < totalIndianPages) filterIndianTable(currentIndianPage + 1);
}

function resetIndianFilters() {
  if (document.getElementById('ind-search')) document.getElementById('ind-search').value = '';
  if (document.getElementById('ind-type-filter')) document.getElementById('ind-type-filter').value = '';
  if (document.getElementById('ind-state-filter')) document.getElementById('ind-state-filter').value = '';
  if (document.getElementById('ind-sort')) document.getElementById('ind-sort').value = 'publications';
  filterIndianTable(1);
}

async function loadIndianNetwork() {
  try {
    const res = await fetch('/api/indian/network');
    const netData = await res.json();
    const container = document.getElementById('indian-network-container');
    if (!container || !window.vis) return;

    // Convert HTML string titles to HTML DOM elements so Vis.js renders bold tags and line breaks
    const processedNodes = (netData.nodes || []).map(node => {
      if (node.title && typeof node.title === 'string') {
        const el = document.createElement('div');
        el.innerHTML = node.title;
        return { ...node, title: el };
      }
      return node;
    });

    const data = {
      nodes: new vis.DataSet(processedNodes),
      edges: new vis.DataSet(netData.edges)
    };

    const options = {
      nodes: {
        shape: 'dot',
        font: { size: 12, color: '#263238', face: 'system-ui' }
      },
      edges: {
        color: { color: '#E2E6EC', highlight: '#D97732', hover: '#D97732' },
        smooth: { type: 'continuous' }
      },
      physics: {
        stabilization: { iterations: 100 },
        barnesHut: { gravitationalConstant: -3800, centralGravity: 0.35, springLength: 130 }
      },
      interaction: { hover: true, tooltipDelay: 100 }
    };

    indNetworkInstance = new vis.Network(container, data, options);

    indNetworkInstance.on('doubleClick', (params) => {
      if (params.nodes && params.nodes.length > 0) {
        const nodeId = params.nodes[0];
        if (nodeId !== 'BHU') {
          openCollabPublicationsModal('institution', nodeId);
        }
      }
    });
  } catch (err) {
    console.error('Error loading Indian collaboration network:', err);
  }
}

function fitIndianNetwork() {
  if (!indNetworkInstance) return;
  if (typeof indNetworkInstance.unselectAll === 'function') {
    indNetworkInstance.unselectAll();
  }
  indNetworkInstance.fit({
    animation: { duration: 300, easingFunction: 'easeInOutQuad' }
  });
}


// ==========================================
// COLLABORATION PUBLICATIONS MODAL
// ==========================================
async function openCollabPublicationsModal(type, targetName) {
  try {
    document.getElementById('modal-collab-title').textContent = `Collaborative Publications: ${targetName}`;
    document.getElementById('modal-collab-sub').textContent = `Category: ${type === 'country' ? 'International Partner Country' : 'Collaborating Indian Institution'} â€¢ Source: BHU Scopus Baseline`;

    document.getElementById('modal-collab-count').textContent = 'Loading...';
    document.getElementById('modal-collab-citations').textContent = 'Loading...';

    const tbody = document.querySelector('#modal-collab-table tbody');
    if (tbody) tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;">Loading publications...</td></tr>';

    document.getElementById('modal-collab-pubs').style.display = 'flex';

    const endpoint = type === 'country' ?
      `/api/international/publications?country=${encodeURIComponent(targetName)}&limit=50` :
      `/api/indian/publications?institution=${encodeURIComponent(targetName)}&limit=50`;

    const res = await fetch(endpoint);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);

    const publications = Array.isArray(data.publications) ? data.publications : [];
    document.getElementById('modal-collab-count').textContent = (Number(data.total) || 0).toLocaleString();
    let totalCits = 0;
    publications.forEach(p => { totalCits += (Number(p.Citations) || 0); });
    document.getElementById('modal-collab-citations').textContent = Number(totalCits).toLocaleString();

    if (tbody) {
      tbody.innerHTML = '';
      if (publications.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;">No publications found.</td></tr>';
        return;
      }

      publications.forEach(pub => {
        const tr = document.createElement('tr');
        const doiLink = pub.DOI
          ? `<a href="https://doi.org/${encodeURIComponent(pub.DOI)}" target="_blank" rel="noopener noreferrer" style="color: #172B4D;">DOI</a>`
          : '-';
        tr.innerHTML = `
          <td>${escapeHtml(pub.Year ?? '-')}</td>
          <td><strong style="color: #D97732;">${(Number(pub.Citations) || 0).toLocaleString()}</strong></td>
          <td><strong>${escapeHtml(pub.Title || '-')}</strong></td>
          <td style="max-width: 180px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;" title="${escapeHtml(pub.Authors || '')}">${escapeHtml(pub.Authors || '-')}</td>
          <td><em>${escapeHtml(pub.Journal || '-')}</em></td>
          <td>${doiLink}</td>
        `;
        tbody.appendChild(tr);
      });
    }
  } catch (err) {
    console.error('Error opening collaboration publications modal:', err);
    const tbody = document.querySelector('#modal-collab-table tbody');
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:#b91c1c;">Unable to load collaborative publications (${escapeHtml(err.message || 'Network error')}).</td></tr>`;
    }
  }
}

function closeCollabModal() {
  document.getElementById('modal-collab-pubs').style.display = 'none';
}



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
            const searchInput = document.getElementById('intl-search') || document.getElementById('country-search');
            if (searchInput) {
              searchInput.value = countryName;
              if (typeof filterCountryTable === 'function') filterCountryTable();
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
        <td><strong style="color: #194C70;">${cits.toLocaleString()}</strong></td>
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

  // 0. Overview Major Academic Units Doughnut Chart
  const ctxTopInsts = document.getElementById('chart-top-insts')?.getContext('2d');
  if (ctxTopInsts && window.Chart) {
    if (charts['top-insts']) charts['top-insts'].destroy();
    const sortedOverview = [...insts].sort((a, b) => (b.Total_Publications || b.publication_participations || 0) - (a.Total_Publications || a.publication_participations || 0)).slice(0, 6);
    charts['top-insts'] = new Chart(ctxTopInsts, {
      type: 'doughnut',
      data: {
        labels: sortedOverview.map(i => i.Institute.replace('Institute of ', '').replace('Faculty of ', '')),
        datasets: [{
          data: sortedOverview.map(i => i.Total_Publications || i.publication_participations || 0),
          backgroundColor: ['#194C70', '#E7C65B', '#2B6A94', '#173F60', '#5A90B5', '#C8A63C']
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 11 } } },
          tooltip: {
            callbacks: {
              label: (item) => ` ${item.label}: ${Number(item.raw).toLocaleString()} publications`
            }
          }
        }
      }
    });
  }

  // Category-to-color mapping for consistent institutional coloring across both ranking charts
  const INST_CATEGORY_COLORS = {
    'Institute of Medical Sciences': '#194C70',
    'Faculty of Dental Sciences': '#2B6A94',
    'Faculty of Ayurveda': '#4882AA',
    'College of Nursing': '#7AA8C7',
    'Institute of Science': '#173F60',
    'Institute of Environment and Sustainable Development': '#255B82',
    'IIT (BHU) / Engineering & Technology': '#E7C65B',
    'Institute of Agricultural Sciences': '#C8A63C',
    'Faculty of Arts': '#3D6E92',
    'Faculty of Sanskrit Vidya Dharma Vijnan': '#5482A3',
    'Faculty of Visual Arts': '#739AB8',
    'Faculty of Social Sciences': '#D6B242',
    'Faculty of Education': '#E2C054',
    'Institute of Management Studies': '#B5922B',
    'Faculty of Commerce': '#9E7D1D',
    'Faculty of Law': '#335975',
    'Mahila Mahavidyalaya': '#65717D',
  };
  function getInstColor(instName) {
    return INST_CATEGORY_COLORS[instName] || '#90a4ae';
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
          backgroundColor: sortedByPubs.map(i => getInstColor(i.Institute)),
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
          backgroundColor: sortedByCits.map(i => getInstColor(i.Institute)),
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
                ctx.fillStyle = '#1e293b';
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
  navigateToPane('pane-departments');
  setTimeout(() => {
    const sel = document.getElementById('select-dept-profile');
    if (sel) {
      for (let i = 0; i < sel.options.length; i++) {
        if (sel.options[i].text.includes(instName) || sel.options[i].value.includes(instName)) {
          sel.selectedIndex = i;
          loadDepartmentProfile();
          break;
        }
      }
    }
  }, 250);
}

// ==========================================
// UPDATED RESEARCHER PUBLICATIONS DIRECTORY
// ==========================================
async function loadResearchers(page = 1) {
  const reqId = ++researchersRequestId;
  currentResearcherPage = Math.max(1, Number(page) || 1);
  const search = document.getElementById('res-search')?.value || '';
  const dept = document.getElementById('res-dept-filter')?.value || '';
  const sortBy = document.getElementById('res-sort')?.value || 'publications';

  const tbody = document.querySelector('#table-researchers tbody');
  if (tbody && !tbody.children.length) {
    tbody.innerHTML = '<tr><td colspan="8" style="text-align: center; padding: 20px; color: var(--bhu-text-muted);">Loading faculty and researcher records...</td></tr>';
  }

  try {
    const res = await fetch(`/api/researchers?page=${currentResearcherPage}&limit=10&search=${encodeURIComponent(search)}&department=${encodeURIComponent(dept)}&sort_by=${encodeURIComponent(sortBy)}`);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    if (reqId !== researchersRequestId) return;

    if (!tbody) return;
    tbody.innerHTML = '';

    const researchers = Array.isArray(data.researchers) ? data.researchers : [];
    const total = Number(data.total) || 0;
    const limit = Number(data.limit) || 10;
    totalResearcherPages = Math.max(1, Math.ceil(total / limit));
    researchersLoadedOnce = true;

    if (researchers.length === 0) {
      tbody.innerHTML = '<tr><td colspan="8" style="text-align: center; padding: 20px; color: var(--bhu-text-muted);">No faculty or researcher records match the selected filters.</td></tr>';
    } else {
      researchers.forEach(r => {
        const fullName = r.Formatted_Full_Name || r.Author_Full_Name || r.Author_Name || 'Unknown Researcher';
        const authorId = r.Author_ID || '';
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td><strong>${escapeHtml(fullName)}</strong></td>
          <td><code>${escapeHtml(authorId)}</code></td>
          <td>${escapeHtml(r.Primary_Department || '—')}</td>
          <td><small>${escapeHtml(r.Primary_Institute || '—')}</small></td>
          <td><strong>${(Number(r.Total_Publications) || 0).toLocaleString()}</strong></td>
          <td><strong style="color: #194C70;">${(Number(r.Total_Citations) || 0).toLocaleString()}</strong></td>
          <td><span class="badge badge-maroon">${escapeHtml(r.H_Index ?? 0)}</span></td>
          <td><button type="button" class="btn btn-outline" style="padding: 3px 8px; font-size: 0.6875rem;">Profile</button></td>
        `;
        const profileBtn = tr.querySelector('button');
        if (profileBtn) {
          profileBtn.addEventListener('click', () => viewResearcherModal(authorId));
        }
        tbody.appendChild(tr);
      });
    }

    renderTablePagination({
      infoId: 'res-page-info',
      numbersId: 'res-page-numbers',
      prevBtnId: 'res-prev-btn',
      nextBtnId: 'res-next-btn',
      page: currentResearcherPage,
      total,
      limit,
      onPageChange: loadResearchers
    });
  } catch (err) {
    if (reqId !== researchersRequestId) return;
    researchersLoadedOnce = false;
    console.error('Error loading researchers:', err);
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="8" style="text-align: center; padding: 20px; color: #b91c1c;">Unable to load faculty and researcher records (${escapeHtml(err.message || 'Network error')}). <button type="button" class="btn btn-outline" style="margin-left: 8px; padding: 3px 10px; font-size: 0.75rem;" onclick="loadResearchers(${currentResearcherPage})">Retry</button></td></tr>`;
    }
    const infoEl = document.getElementById('res-page-info');
    if (infoEl) infoEl.textContent = 'Unable to load records';
  }
}

function resetResearcherFilters() {
  const searchEl = document.getElementById('res-search');
  const deptEl = document.getElementById('res-dept-filter');
  const sortEl = document.getElementById('res-sort');
  if (searchEl) searchEl.value = '';
  if (deptEl) deptEl.value = '';
  if (sortEl) sortEl.value = 'publications';
  loadResearchers(1);
}

// ==========================================
// YEAR-WISE RESEARCH OUTPUT & CITATION ANALYSIS
// ==========================================
let yearWiseSummary = null;
let activeYearWiseTab = 'department';
let currentYearWisePage = 1;
let totalYearWisePages = 1;
let ywTableRequestId = 0;
let ywCompareRequestId = 0;
let yearWiseLoadedOnce = false;
let yearWisePageSize = 10;
let yearWiseEntities = { department: [], faculty: [], institute: [] };
let selectedYearWiseEntity = '';

function onYearWisePageSizeChange() {
  const sel = document.getElementById('yw-page-size');
  yearWisePageSize = sel ? (parseInt(sel.value, 10) || 10) : 10;
  loadYearWiseTable(1);
}

async function loadYearWiseModule() {
  try {
    const [summaryRes, entitiesRes] = await Promise.all([
      fetch('/api/year_wise/summary'),
      fetch('/api/year_wise/entities')
    ]);
    const summaryData = await summaryRes.json().catch(() => ({}));
    const entitiesData = await entitiesRes.json().catch(() => ({}));
    if (!summaryRes.ok) throw new Error(summaryData.error || `Summary HTTP ${summaryRes.status}`);
    if (!entitiesRes.ok) throw new Error(entitiesData.error || `Entities HTTP ${entitiesRes.status}`);

    yearWiseSummary = summaryData;
    yearWiseEntities = {
      department: Array.isArray(entitiesData.department) ? entitiesData.department : [],
      faculty: Array.isArray(entitiesData.faculty) ? entitiesData.faculty : [],
      institute: Array.isArray(entitiesData.institute) ? entitiesData.institute : []
    };
    yearWiseLoadedOnce = true;

    populateYearWiseControls();
    populateYearWiseEntityDropdown(activeYearWiseTab || 'department');
    await applyYearWiseFilters();
  } catch (err) {
    yearWiseLoadedOnce = false;
    console.error('Error loading year-wise summary:', err);
    const tbody = document.getElementById('tbody-year-wise');
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="9" style="text-align: center; padding: 20px; color: #b91c1c;">Unable to load year-wise performance data (${escapeHtml(err.message || 'Network error')}). <button type="button" class="btn btn-outline" style="margin-left: 8px; padding: 3px 10px; font-size: 0.75rem;" onclick="loadYearWiseModule()">Retry</button></td></tr>`;
    }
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
  let startYear = parseInt(document.getElementById('yw-start-year')?.value || '1990', 10);
  let endYear = parseInt(document.getElementById('yw-end-year')?.value || '2026', 10);
  if (!Number.isFinite(startYear)) startYear = 1990;
  if (!Number.isFinite(endYear)) endYear = 2026;
  if (startYear > endYear) [startYear, endYear] = [endYear, startYear];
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

  const compReqId = ++ywCompareRequestId;
  try {
    const compRes = await fetch(`/api/year_wise/compare?${queryParams.toString()}`);
    const compData = await compRes.json().catch(() => []);
    if (!compRes.ok || !Array.isArray(compData)) {
      throw new Error((compData && compData.error) || `HTTP ${compRes.status}`);
    }
    if (compReqId === ywCompareRequestId) {
      renderYearWiseLineCharts(compData, unitsToFetch, startYear, endYear, metric);
    }
  } catch (err) {
    if (compReqId === ywCompareRequestId) {
      console.error('Error fetching year-wise comparison data:', err);
    }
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

  const colors = ['#194C70', '#E7C65B', '#2B6A94', '#173F60', '#C8A63C', '#5A90B5', '#65717D', '#9E7D1D'];
  const pubsCard = document.getElementById('chart-yw-pubs-line')?.closest('.chart-card');
  const citsCard = document.getElementById('chart-yw-cits-line')?.closest('.chart-card');
  if (pubsCard) pubsCard.style.display = metric === 'citations' ? 'none' : '';
  if (citsCard) citsCard.style.display = metric === 'publications' ? 'none' : '';

  // A. Publications Line Chart
  const ctxPubs = document.getElementById('chart-yw-pubs-line')?.getContext('2d');
  if (ctxPubs && window.Chart && metric !== 'citations') {
    if (charts['yw-pubs-line']) charts['yw-pubs-line'].destroy();

    const pubDatasets = units.map((unit, idx) => {
      const unitRecords = compData.filter(d => d.Unit === unit);
      const yearMap = {};
      unitRecords.forEach(r => { yearMap[r.Year] = Number(r.Total_Publications) || 0; });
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
  if (ctxCits && window.Chart && metric !== 'publications') {
    if (charts['yw-cits-line']) charts['yw-cits-line'].destroy();

    const citDatasets = units.map((unit, idx) => {
      const unitRecords = compData.filter(d => d.Unit === unit);
      const yearMap = {};
      unitRecords.forEach(r => { yearMap[r.Year] = Number(r.Total_Citations) || 0; });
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

    let ths = '<th style="position: sticky; left: 0; background: #F5F6F8; z-index: 2;">Academic Unit</th>';
    years.forEach(y => { ths += `<th style="padding: 4px 6px; font-size: 0.625rem;">'${String(y).slice(2)}</th>`; });

    let trs = '';
    matrixData.forEach(row => {
      const unitName = row.department || row.faculty || row.institute;
      let tds = `<td style="position: sticky; left: 0; background: #ffffff; font-weight: 600; white-space: nowrap; font-size: 0.6875rem; z-index: 1;">${unitName}</td>`;
      row.values.forEach(v => {
        const ratio = v / maxVal;
        const bg = isCitations
          ? `rgba(231, 198, 91, ${Math.min(0.9, Math.max(0.08, ratio))})`
          : `rgba(25, 76, 112, ${Math.min(0.92, Math.max(0.06, ratio))})`;
        const textCol = isCitations ? '#173F60' : (ratio > 0.45 ? '#FFFFFF' : '#263746');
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

  const levelPlural = level === 'faculty' ? 'faculties' : `${level}s`;
  let endpoint = `/api/year_wise/${levelPlural}?${queryParams.toString()}`;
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
            backgroundColor: '#194C70',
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
              backgroundColor: '#194C70',
              yAxisID: 'y'
            },
            {
              label: 'Total Citations',
              data: cits,
              type: 'line',
              borderColor: '#C8A63C',
              backgroundColor: '#E7C65B',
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
  const reqId = ++ywTableRequestId;
  currentYearWisePage = Math.max(1, Number(page) || 1);
  const level = activeYearWiseTab;
  const singleYear = document.getElementById('yw-year-select')?.value;
  const startYear = document.getElementById('yw-start-year')?.value;
  const endYear = document.getElementById('yw-end-year')?.value;
  const search = document.getElementById('yw-table-search')?.value || '';

  const params = new URLSearchParams();
  params.set('page', String(currentYearWisePage));
  params.set('limit', String(yearWisePageSize));
  params.set('search', search);
  if (singleYear) params.set('year', singleYear);
  else {
    if (startYear) params.set('start_year', startYear);
    if (endYear) params.set('end_year', endYear);
  }
  // Apply entity filter from combobox
  if (selectedYearWiseEntity) params.set(level, selectedYearWiseEntity);

  const thead = document.getElementById('thead-year-wise');
  const tbody = document.getElementById('tbody-year-wise');
  if (!thead || !tbody) return;
  const colCount = level === 'department' ? 9 : 7;

  if (level === 'faculty') {
    thead.innerHTML = `
      <tr>
        <th>Year</th>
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
        <th>Year</th>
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
        <th>Year</th>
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

  if (!tbody.children.length) {
    tbody.innerHTML = `<tr><td colspan="${colCount}" style="text-align: center; padding: 20px; color: var(--bhu-text-muted);">Loading year-wise records...</td></tr>`;
  }

  try {
    const levelPlural = level === 'faculty' ? 'faculties' : `${level}s`;
    const res = await fetch(`/api/year_wise/${levelPlural}?${params.toString()}`);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    if (reqId !== ywTableRequestId) return;

    tbody.innerHTML = '';
    const records = Array.isArray(data.records) ? data.records : [];
    const total = Number(data.total) || 0;
    const limit = Number(data.limit) || yearWisePageSize;
    totalYearWisePages = Math.max(1, Math.ceil(total / limit));

    if (records.length === 0) {
      tbody.innerHTML = `<tr><td colspan="${colCount}" style="text-align: center; padding: 20px; color: var(--bhu-text-muted);">No matching year-wise records found.</td></tr>`;
    } else {
      records.forEach(r => {
        const tr = document.createElement('tr');
        const pubs = (Number(r.Total_Publications) || 0).toLocaleString();
        const cits = (Number(r.Total_Citations) || 0).toLocaleString();
        const avg = formatAvgCits(r.Avg_Citations);
        const pubPct = escapeHtml(r.Publication_Contribution_Pct ?? 0);
        const citPct = escapeHtml(r.Citation_Contribution_Pct ?? 0);

        if (level === 'faculty') {
          tr.innerHTML = `
            <td><strong>${escapeHtml(r.Year)}</strong></td>
            <td><strong>${escapeHtml(r.Faculty || '—')}</strong></td>
            <td><strong>${pubs}</strong></td>
            <td><strong style="color: #194C70;">${cits}</strong></td>
            <td>${avg}</td>
            <td><span class="badge badge-blue">${pubPct}%</span></td>
            <td><span class="badge badge-gold">${citPct}%</span></td>
          `;
        } else if (level === 'institute') {
          tr.innerHTML = `
            <td><strong>${escapeHtml(r.Year)}</strong></td>
            <td><strong>${escapeHtml(r.Institute || '—')}</strong></td>
            <td><strong>${pubs}</strong></td>
            <td><strong style="color: #194C70;">${cits}</strong></td>
            <td>${avg}</td>
            <td><span class="badge badge-blue">${pubPct}%</span></td>
            <td><span class="badge badge-gold">${citPct}%</span></td>
          `;
        } else {
          tr.innerHTML = `
            <td><strong>${escapeHtml(r.Year)}</strong></td>
            <td><strong>${escapeHtml(r.Department || '—')}</strong></td>
            <td><small>${escapeHtml(r.Institute || '—')}</small></td>
            <td><small>${escapeHtml(r.Faculty || '—')}</small></td>
            <td><strong>${pubs}</strong></td>
            <td><strong style="color: #194C70;">${cits}</strong></td>
            <td>${avg}</td>
            <td><span class="badge badge-blue">${pubPct}%</span></td>
            <td><span class="badge badge-gold">${citPct}%</span></td>
          `;
        }
        tbody.appendChild(tr);
      });
    }

    renderTablePagination({
      infoId: 'yw-page-info',
      numbersId: 'yw-page-numbers',
      prevBtnId: 'yw-prev-btn',
      nextBtnId: 'yw-next-btn',
      page: currentYearWisePage,
      total,
      limit,
      onPageChange: loadYearWiseTable
    });
  } catch (err) {
    if (reqId !== ywTableRequestId) return;
    console.error('Error loading year-wise table:', err);
    tbody.innerHTML = `<tr><td colspan="${colCount}" style="text-align: center; padding: 20px; color: #b91c1c;">Unable to load year-wise records (${escapeHtml(err.message || 'Network error')}). <button type="button" class="btn btn-outline" style="margin-left: 8px; padding: 3px 10px; font-size: 0.75rem;" onclick="loadYearWiseTable(${currentYearWisePage})">Retry</button></td></tr>`;
    const infoEl = document.getElementById('yw-page-info');
    if (infoEl) infoEl.textContent = 'Unable to load records';
  }
}

function prevYearWisePage() {
  if (currentYearWisePage > 1) loadYearWiseTable(currentYearWisePage - 1);
}

function nextYearWisePage() {
  if (currentYearWisePage < totalYearWisePages) loadYearWiseTable(currentYearWisePage + 1);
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

async function exportYearWiseTableCSV() {
  const level = activeYearWiseTab || 'department';
  const singleYear = document.getElementById('yw-year-select')?.value;
  const startYear = document.getElementById('yw-start-year')?.value;
  const endYear = document.getElementById('yw-end-year')?.value;
  const search = document.getElementById('yw-table-search')?.value || '';

  const params = new URLSearchParams();
  params.set('page', '1');
  params.set('limit', '100000');
  params.set('search', search);
  if (singleYear) {
    params.set('year', singleYear);
  } else {
    if (startYear) params.set('start_year', startYear);
    if (endYear) params.set('end_year', endYear);
  }
  if (selectedYearWiseEntity) {
    params.set(level, selectedYearWiseEntity);
  }

  const levelPlural = level === 'faculty' ? 'faculties' : `${level}s`;
  try {
    const res = await fetch(`/api/year_wise/${levelPlural}?${params.toString()}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    const records = data.records || [];

    let headers, keys;
    if (level === 'faculty') {
      headers = ['Year', 'Faculty', 'Total Publications', 'Total Citations', 'Avg Citations', 'Pub Contribution (%)', 'Citation Contribution (%)'];
      keys = ['Year', 'Faculty', 'Total_Publications', 'Total_Citations', 'Avg_Citations', 'Publication_Contribution_Pct', 'Citation_Contribution_Pct'];
    } else if (level === 'institute') {
      headers = ['Year', 'Institute', 'Total Publications', 'Total Citations', 'Avg Citations', 'Pub Contribution (%)', 'Citation Contribution (%)'];
      keys = ['Year', 'Institute', 'Total_Publications', 'Total_Citations', 'Avg_Citations', 'Publication_Contribution_Pct', 'Citation_Contribution_Pct'];
    } else {
      headers = ['Year', 'Department', 'Institute', 'Faculty', 'Total Publications', 'Total Citations', 'Avg Citations', 'Pub Contribution (%)', 'Citation Contribution (%)'];
      keys = ['Year', 'Department', 'Institute', 'Faculty', 'Total_Publications', 'Total_Citations', 'Avg_Citations', 'Publication_Contribution_Pct', 'Citation_Contribution_Pct'];
    }

    const escapeCsv = (val) => {
      const s = val === null || val === undefined ? '' : String(val);
      return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
    };

    const csvRows = [headers.map(escapeCsv).join(',')];
    records.forEach(r => {
      csvRows.push(keys.map(k => escapeCsv(r[k])).join(','));
    });

    const blob = new Blob([csvRows.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${level}_table.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  } catch (err) {
    console.error('Error exporting year-wise table CSV:', err);
  }
}

function resetYearWiseFilters() {
  const levelSel = document.getElementById('yw-level-select');
  const prevLevel = levelSel ? levelSel.value : 'department';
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

  populateYearWiseUnits();
  if (prevLevel !== 'department') {
    // Sync level tab UI back to department only when top level selector had changed
    activeYearWiseTab = 'department';
    ['dept', 'fac', 'inst'].forEach(t => {
      const btn = document.getElementById(`btn-tab-${t}`);
      if (btn) btn.className = t === 'dept' ? 'btn btn-primary' : 'btn btn-outline';
    });
    populateYearWiseEntityDropdown('department');
  }
  applyYearWiseFilters();
}

function resetYearWiseTableFilters() {
  const searchEl = document.getElementById('yw-table-search');
  if (searchEl) searchEl.value = '';
  const sizeSel = document.getElementById('yw-page-size');
  if (sizeSel) sizeSel.value = '10';
  yearWisePageSize = 10;
  switchYearWiseTableTab('department');
}


// ==========================================
// ENTITY COMBOBOX — Year-Wise Table Filter
// ==========================================

function ywGetDefaultLabel(tab) {
  if (tab === 'faculty') return 'All Faculties';
  if (tab === 'institute') return 'All Institutes';
  return 'All Departments';
}

function ywGetSearchPlaceholder(tab) {
  if (tab === 'faculty') return 'Search faculties...';
  if (tab === 'institute') return 'Search institutes...';
  return 'Search departments...';
}

function populateYearWiseEntityDropdown(tab) {
  // Always sync to the passed tab (called after activeYearWiseTab is set)
  selectedYearWiseEntity = '';
  const label = document.getElementById('yw-entity-label');
  const filterInput = document.getElementById('yw-entity-filter-input');
  const menu = document.getElementById('yw-entity-menu');
  const trigger = document.getElementById('yw-entity-trigger');

  if (label) label.textContent = ywGetDefaultLabel(tab);
  if (filterInput) {
    filterInput.placeholder = ywGetSearchPlaceholder(tab);
    filterInput.value = '';
  }
  if (menu) menu.style.display = 'none';
  if (trigger) trigger.setAttribute('aria-expanded', 'false');

  ywRenderEntityOptions(tab, '');
}

function ywRenderEntityOptions(tab, filter) {
  const container = document.getElementById('yw-entity-options');
  if (!container) return;

  const list = (yearWiseEntities[tab] || []);
  const q = (filter || '').toLowerCase().trim();
  const filtered = q ? list.filter(e => e.toLowerCase().includes(q)) : list;

  const defaultLabel = ywGetDefaultLabel(tab);
  const isAllActive = !selectedYearWiseEntity;

  let html = `<div class="yw-entity-option" role="option"
    onclick="ywSelectEntity('')"
    style="padding:7px 12px;cursor:pointer;font-size: 0.8125rem;border-radius:4px;
           color:${isAllActive ? '#172B4D' : '#555'};
           background:${isAllActive ? '#e8edf5' : ''};
           font-weight:${isAllActive ? '700' : '400'};">
    ${defaultLabel}
  </div>`;

  filtered.forEach(e => {
    const isActive = (e === selectedYearWiseEntity);
    const escaped = e.replace(/\\/g, '\\\\').replace(/'/g, "\\'");
    html += `<div class="yw-entity-option" role="option"
      onclick="ywSelectEntity('${escaped}')"
      title="${e.replace(/"/g, '&quot;')}"
      style="padding:7px 12px;cursor:pointer;font-size: 0.8125rem;border-radius:4px;
             white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
             color:${isActive ? '#fff' : '#172B4D'};
             background:${isActive ? '#172B4D' : ''};
             font-weight:${isActive ? '700' : '400'};">
      ${e}
    </div>`;
  });

  if (filtered.length === 0 && q) {
    html += `<div style="padding:10px 12px;color:#999;font-size: 0.75rem;font-style:italic;">No matches found</div>`;
  }

  container.innerHTML = html;

  // Hover effects
  container.querySelectorAll('.yw-entity-option').forEach(el => {
    const isActive = el.style.background === 'rgb(23, 43, 77)' || el.style.background === '#172B4D';
    if (!isActive) {
      el.addEventListener('mouseenter', () => { el.style.background = '#f0f4fa'; });
      el.addEventListener('mouseleave', () => { el.style.background = ''; });
    }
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
    ywRenderEntityOptions(activeYearWiseTab, '');
  }
}

function filterYearWiseEntityOptions() {
  const q = document.getElementById('yw-entity-filter-input')?.value || '';
  ywRenderEntityOptions(activeYearWiseTab, q);
}

function ywSelectEntity(entity) {
  selectedYearWiseEntity = entity;
  const tab = activeYearWiseTab;
  const label = document.getElementById('yw-entity-label');
  if (label) label.textContent = entity || ywGetDefaultLabel(tab);
  const menu = document.getElementById('yw-entity-menu');
  if (menu) menu.style.display = 'none';
  const trigger = document.getElementById('yw-entity-trigger');
  if (trigger) trigger.setAttribute('aria-expanded', 'false');
  // Re-render options so active state updates
  ywRenderEntityOptions(tab, '');
  loadYearWiseTable(1);
}

// Legacy alias so HTML onclick="selectYearWiseEntity(...)" still works if present
function selectYearWiseEntity(entity) { ywSelectEntity(entity); }

// Close menu on outside click
document.addEventListener('click', function (e) {
  const combobox = document.getElementById('yw-entity-combobox');
  const menu = document.getElementById('yw-entity-menu');
  if (combobox && menu && !combobox.contains(e.target)) {
    menu.style.display = 'none';
    const trigger = document.getElementById('yw-entity-trigger');
    if (trigger) trigger.setAttribute('aria-expanded', 'false');
  }
});
