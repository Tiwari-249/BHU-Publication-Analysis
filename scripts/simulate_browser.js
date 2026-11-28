const fs = require('fs');

const html = fs.readFileSync('app/templates/index.html', 'utf8');
const js = fs.readFileSync('app/static/js/dashboard.js', 'utf8');

// Mock simple DOM environment
const elements = {};
const listeners = {};

// Parse all IDs from HTML
const idMatches = html.matchAll(/id=["']([a-zA-Z0-9_\-]+)["']/g);
for (const m of idMatches) {
  elements[m[1]] = {
    id: m[1],
    textContent: '',
    value: '',
    innerHTML: '',
    style: {},
    classList: { add: () => {}, remove: () => {} },
    querySelector: (sel) => ({ innerHTML: '', appendChild: () => {} }),
    querySelectorAll: () => [],
    appendChild: () => {},
    addEventListener: () => {},
    closest: () => ({ requestFullscreen: () => {} }),
    getContext: () => ({
      fillRect: () => {},
      measureText: () => ({ width: 10 }),
      save: () => {},
      restore: () => {},
      stroke: () => {},
      beginPath: () => {},
      moveTo: () => {},
      lineTo: () => {},
      fillText: () => {}
    })
  };
}

global.document = {
  getElementById: (id) => {
    if (!elements[id]) {
      console.warn(`[DOM WARN] getElementById: element '#${id}' NOT FOUND in index.html!`);
      return null;
    }
    return elements[id];
  },
  querySelector: (sel) => {
    const id = sel.replace('#', '').split(' ')[0];
    if (elements[id]) return elements[id];
    console.warn(`[DOM WARN] querySelector: element '${sel}' NOT FOUND!`);
    return null;
  },
  querySelectorAll: (sel) => {
    return [];
  },
  addEventListener: (event, cb) => {
    listeners[event] = cb;
  }
};

global.window = {
  Chart: class {
    constructor(ctx, config) { this.config = config; }
    destroy() {}
    resize() {}
    update() {}
    static getChart() { return null; }
  },
  vis: {
    DataSet: class {
      constructor(items) { this.items = items || []; }
      clear() {}
      add() {}
      forEach() {}
      get() { return null; }
    },
    Network: class {
      constructor(container, data, options) {}
      once(ev, cb) { cb(); }
      on() {}
      setOptions() {}
      fit() {}
      focus() {}
      selectNodes() {}
    }
  },
  addEventListener: () => {}
};

global.Chart = global.window.Chart;
global.vis = global.window.vis;

// Mock fetch
global.fetch = async (url) => {
  return {
    json: async () => {
      if (url.includes('/api/kpis')) return { total_records: 48676, total_citations: 1093423, institutional_h_index: 291, total_departments: 110, total_researchers: 87971, international_collaborations: 8916, interdepartmental_collaborations: 7973, unique_publications: 48529 };
      if (url.includes('/api/annual_trends')) return [];
      if (url.includes('/api/departments')) return [];
      if (url.includes('/api/institutes')) return [];
      if (url.includes('/api/document_types')) return [];
      if (url.includes('/api/three_periods')) return [];
      if (url.includes('/api/citation_tiers')) return { citation_tiers: [], zero_citations: {}, super_cited: [], top_publications: [] };
      if (url.includes('/api/collaboration_network')) return { nodes: [], edges: [] };
      if (url.includes('/api/collaboration_pairs')) return [];
      if (url.includes('/api/international/countries')) return [];
      if (url.includes('/api/international/regions')) return [];
      if (url.includes('/api/international/network')) return { nodes: [], edges: [] };
      if (url.includes('/api/indian/')) return [];
      if (url.includes('/api/researchers')) return { researchers: [], total: 0, page: 1, limit: 20 };
      if (url.includes('/api/publications')) return { publications: [], total: 0, page: 1, limit: 20 };
      if (url.includes('/api/subjects/summary')) return { summary: {}, subjects: [] };
      if (url.includes('/api/subjects/matrix')) return [];
      if (url.includes('/api/domains/summary')) return { summary: {}, domains: [] };
      if (url.includes('/api/domains/themes')) return { emerging_themes: [], declining_themes: [] };
      if (url.includes('/api/year_wise/summary')) return { years: [], top_departments: [], top_faculties: [], top_institutes: [] };
      if (url.includes('/api/year_wise/')) return { records: [], total: 0 };
      if (url.includes('/api/filter_options')) return { departments: [], institutes: [], doc_types: [] };
      return {};
    }
  };
};

console.log("Evaluating dashboard.js in Node mock DOM...");
try {
  eval(js);
  console.log("dashboard.js evaluated successfully without syntax error.");
  
  if (listeners['DOMContentLoaded']) {
    console.log("Triggering DOMContentLoaded...");
    listeners['DOMContentLoaded']();
    console.log("DOMContentLoaded finished.");
  }
} catch (e) {
  console.error("RUNTIME ERROR IN DASHBOARD.JS:", e);
}
