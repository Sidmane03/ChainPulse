"use strict";

const $ = selector => document.querySelector(selector);
const $$ = selector => Array.from(document.querySelectorAll(selector));

const ICONS = {
  Findings: "M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01",
  "Scan history": "M3 12a9 9 0 1 0 3-6.7L3 8M3 3v5h5M12 7v5l3 2",
  Coverage: "M12 2l8 3v6c0 5-3.4 9.7-8 11-4.6-1.3-8-6-8-11V5l8-3zM9 12l2 2 4-4",
  "MCP & AI watchlist": "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20",
  "Shared packages": "M12 2 3 7l9 5 9-5-9-5zM3 17l9 5 9-5M3 12l9 5 9-5",
  Guide: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01",
  lock: "M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4",
  menu: "M3 6h18M3 12h18M3 18h18",
  shieldAlert: "M12 2l8 3v6c0 5-3.4 9.7-8 11-4.6-1.3-8-6-8-11V5l8-3zM12 8v4M12 16h.01",
  check: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M8 12l3 3 5-6",
  down: "M6 9l6 6 6-6",
  next: "M9 6l6 6-6 6",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  calendar: "M4 5h16v16H4zM4 10h16M8 3v4M16 3v4",
  plus: "M12 5v14M5 12h14",
  search: "M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16M21 21l-4.35-4.35",
  sliders: "M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0M14 4v4M8 10v4M16 16v4",
  sort: "M3 6h12M3 12h8M3 18h4M17 6v12m0 0-3-3m3 3 3-3",
  close: "M6 6l12 12M6 18 18 6",
  copy: "M9 9h10v10H9zM5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1",
  box: "M21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4a2 2 0 0 0 1-1.7zM3.3 7 12 12l8.7-5M12 22V12",
  file: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6",
  link: "M14 3h7v7M10 14 21 3M19 14v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h5",
  info: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20M12 16v-4M12 8h.01",
  reset: "M4 10a8 8 0 1 1 1.5 6.5M4 4v6h6",
};

const icon = name => `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;
const esc = value => String(value ?? "Unknown").replace(/[&<>"']/g, c =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const fmtDate = stamp => stamp ? new Date(stamp).toLocaleDateString("en-US",
  { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }) : "Unknown";
const fmtShortDate = stamp => stamp ? new Date(stamp).toLocaleDateString("en-US",
  { month: "short", day: "numeric", timeZone: "UTC" }) : "Unknown";
const fmtTime = stamp => stamp ? `${fmtDate(stamp)} · ${new Date(stamp).toISOString().slice(11, 16)} UTC` : "Unknown";
const fmtPct = p => p == null ? "Unknown" : `${Number((100 * p).toPrecision(3))}%`;
const fmtPctPrecise = p => p == null ? "Unknown" : `${(100 * p).toFixed(2)}%`;
const fmtKev = listed => listed == null ? "Unknown" : listed ? "Listed" : "Not listed";
const fmtDownloads = n => {
  if (n == null) return "Unknown";
  if (n >= 1e9) return `${(n / 1e9).toFixed(1)}B/mo`;
  if (n >= 1e6) return `${(n / 1e6).toFixed(1)}M/mo`;
  if (n >= 1e3) return `${(n / 1e3).toFixed(1)}K/mo`;
  return `${n}/mo`;
};
const option = (key, label, active) =>
  `<option value="${esc(key)}" ${active ? "selected" : ""}>${esc(label)}</option>`;

const NAV_GROUPS = [
  { label: "My project", items: ["Findings", "Scan history", "Coverage"], eco: false },
  { label: "Ecosystem", items: ["MCP & AI watchlist", "Shared packages"], eco: true },
];
const STATES = { new: "New", persistent: "Persistent", gone: "No longer observed" };
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

const dialog = $("#dialog");
const sidebar = $("#sidebar");
const navBackdrop = $("#navBackdrop");
const menuToggle = $("#menuToggle");

let data = null;
let report = null;
let selected = null;
let view = "Findings";
let requestSeq = 0;
let lastLoadParams = {};
let lastFocused = null;
let lastScrollY = 0;

// Separate persisted filter states per workspace
let projFilters = { search: "", ecosystem: "", priority: "", kev: "", malicious: "", sort: "priority" };
let groupMode = null; // null = auto (By version when duplicates exist)
let filtersOpen = false;

let ecoData = null;
let ecoFilters = { category: "all", ecosystem: "all", priority: "all", sort: "priority", q: "", since: "" };
let sharedFilters = { q: "", category: "all", ecosystem: "all" };

const priorityIdx = p => Math.max(0, (data?.priorities || []).indexOf(p));
const badge = priority => `<span class="badge p${priorityIdx(priority)}"><i class="dot"></i>${esc(priority)}</span>`;
const findScan = id => data?.scans?.find(row => row.scan_id === id);
const baseQuery = () => data?.demo ? { demo: 1 } : { project: data.project };
const hasDuplicates = () => {
  if (!report?.findings?.length) return false;
  const seen = new Set();
  for (const f of report.findings) {
    const key = `${f.ecosystem}\0${f.package}\0${f.version}`;
    if (seen.has(key)) return true;
    seen.add(key);
  }
  return false;
};
const activeGroupMode = () => groupMode || (hasDuplicates() ? "version" : "all");

function projectDisplay(id, reportObj = null) {
  if (!id) return { name: "Unnamed project", sub: "" };
  if (UUID_RE.test(id)) {
    const firstInput = reportObj?.inputs ? Object.values(reportObj.inputs)[0] : null;
    const base = firstInput ? String(firstInput).split(/[\\/]/).pop() : "";
    return {
      name: base || "Unnamed project",
      sub: `ID ending in ${id.slice(-6)}`,
      isUuid: true,
    };
  }
  return { name: id, sub: reportObj?.inputs ? Object.values(reportObj.inputs).map(p => String(p).split(/[\\/]/).pop()).join(" + ") : "", isUuid: false };
}

function unknownPill(text = "Unknown") {
  return `<span class="tag tagUnknown">${esc(text)}</span>`;
}

function setNavOpen(open) {
  sidebar.classList.toggle("open", open);
  navBackdrop.hidden = !open;
  menuToggle.setAttribute("aria-expanded", String(open));
}

function renderSidebar() {
  $("#nav").innerHTML = NAV_GROUPS.map(group => `
    <div>
      <div class="navGroupLabel">${esc(group.label)}</div>
      <div class="navGroup">
        ${group.items.map(name => `
          <button class="navItem ${group.eco ? "eco" : ""}" data-tab="${esc(name)}"
            aria-current="${view === name ? "page" : "false"}">
            ${icon(name)}<span>${esc(name)}</span>
          </button>`).join("")}
      </div>
    </div>`).join("");
  document.title = `ChainPulse · ${view}`;
}

async function api(url, options) {
  const response = await fetch(url, options);
  let result;
  try { result = await response.json(); }
  catch { throw new Error("Unexpected response from local server."); }
  if (!response.ok) throw new Error(result.error || "Request failed.");
  return result;
}

function showError(message, showRetry = true) {
  const el = $("#error");
  el.hidden = false;
  el.innerHTML = `<span>${esc(message)}${report ? ` Showing last loaded result from ${fmtDate(report.observed_at)}.` : ""}</span>
    ${showRetry ? `<button class="btn" id="retryBtn">Retry</button>` : ""}`;
  const btn = $("#retryBtn");
  if (btn) btn.onclick = () => (isEcoView() ? loadWatchlist() : load(lastLoadParams, view));
}

const isEcoView = () => view === "MCP & AI watchlist" || view === "Shared packages";

async function load(params = {}, nextView = "Findings") {
  lastLoadParams = params;
  const seq = ++requestSeq;
  $("#error").hidden = true;
  try {
    const result = await api("/data?" + new URLSearchParams(params));
    if (seq !== requestSeq) return;
    data = result;
    report = data.report;
    selected = report && findScan(report.scan_id);
    if (nextView === "Findings" || !isEcoView()) {
      groupMode = null;
      projFilters = { search: "", ecosystem: "", priority: "", kev: "", malicious: "", sort: "priority" };
      filtersOpen = false;
    }
    view = nextView;
    render();
    window.scrollTo(0, 0);
  } catch (error) {
    if (seq !== requestSeq) return;
    showError(error.message);
    if (!data) $("#page").innerHTML = `<div class="card emptyState"><h3>Could not load reports</h3><p>${esc(error.message)}</p></div>`;
  }
}

async function loadWatchlist() {
  $("#error").hidden = true;
  try {
    const params = new URLSearchParams({ ...ecoFilters, limit: 100 });
    if (data?.demo) params.set("demo", "1");
    ecoData = await api("/watchlist?" + params);
    render();
  } catch (error) {
    showError(error.message);
  }
}

function render() {
  renderSidebar();
  if (isEcoView()) {
    renderEcoHeader();
    $("#page").innerHTML = ecoData
      ? (view === "MCP & AI watchlist" ? renderWatchlist() : renderSharedPackages())
      : '<div class="card emptyState"><p>Loading ecosystem watchlist…</p></div>';
    if (ecoData) {
      if (view === "MCP & AI watchlist") bindWatchlistFilters();
      else bindSharedFilters();
    }
    $("#footer").innerHTML = `<span>${ecoData?.demo ? "Fictional demo watchlist. " : ""}Watchlist snapshot from ${ecoData ? fmtDate(ecoData.meta.collected) : "local database"}. Published dates come from each advisory.</span>
      <button class="linkViolet" data-action="guide">How ranking works</button>`;
    return;
  }

  renderProjectHeader();
  if (!selected) {
    const legacyNote = data?.legacy
      ? `${data.legacy} older report${data.legacy === 1 ? "" : "s"} lack coverage details and are excluded. Run a new scan to include this project.`
      : "Choose a package-lock.json (v3) or requirements.txt file to start scanning, or explore the labeled demo.";
    $("#page").innerHTML = `<div class="card emptyState">
      <h3>${data?.legacy ? "No compatible scans yet" : "No project scan selected"}</h3>
      <p>${esc(legacyNote)}</p>
      <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap">
        <button class="btn btnPrimary" id="emptyNewScan">${icon("plus")}New scan</button>
        ${data?.demo ? "" : '<button class="btn" id="emptyDemo">Open demo</button>'}
      </div></div>`;
    $("#emptyNewScan").onclick = scanForm;
    if ($("#emptyDemo")) $("#emptyDemo").onclick = () => load({ demo: 1 }, "Findings");
    $("#footer").innerHTML = `<span>A version match alone cannot establish installation or compromise.</span>`;
    return;
  }

  if (view === "Findings") {
    $("#page").innerHTML = renderFindingsPage();
    bindFindingsEvents();
  } else if (view === "Scan history") {
    $("#page").innerHTML = renderHistoryPage();
  } else {
    $("#page").innerHTML = renderCoveragePage();
  }

  const footText = `${data.demo ? "Fictional demo data. " : ""}A version match alone cannot establish installation or compromise.`;
  $("#footer").innerHTML = `<span>${footText}</span>
    <button class="linkTeal" data-action="guide">How ranking works</button>`;
}

function renderProjectHeader() {
  const disp = projectDisplay(data.project, report);
  const ecoList = report ? Object.keys(report.inputs).join(" & ") : "";
  const scans = data.scans.slice().reverse().map((s, i) =>
    option(s.scan_id, `${i ? "" : "Latest · "}${fmtDate(s.observed_at)}${s.incomplete ? " · Incomplete" : ""}`, s === selected));
  const covLabel = report
    ? (report.incomplete
      ? `<button class="linkAmber" data-tab="Coverage">Incomplete coverage ${icon("next")}</button>`
      : `<button class="linkTeal" data-tab="Coverage">${icon("check")}Complete coverage ${icon("next")}</button>`)
    : "";

  $("#project").innerHTML = `
    <div class="headIdentity">
      <div class="titleRow">
        <button class="projectBtn" id="switchProject" aria-haspopup="dialog">
          <span>${esc(disp.name)}</span>${icon("down")}
        </button>
        ${data.demo ? '<span class="tag tagDemo">Demo data</span>' : ""}
      </div>
      <div class="metaLine">
        ${report ? `${icon("box")}<span>${report.dependencies.length} version${report.dependencies.length === 1 ? "" : "s"} checked</span>
          <span class="metaSep">·</span><span>${esc(ecoList)}</span>
          <span class="metaSep">·</span>${covLabel}` : (disp.sub ? `<span>${esc(disp.sub)}</span>` : "<span>No compatible reports</span>")}
      </div>
    </div>
    <div class="headActions">
      ${selected ? `<label class="picker">${icon("calendar")}<span>${fmtDate(report.observed_at)}</span>${icon("down")}
        <select id="scanSelect" aria-label="Selected scan">${scans.join("")}</select></label>` : ""}
      <button class="btn btnPrimary" id="newScan">${icon("plus")}New scan</button>
    </div>`;

  $("#switchProject").onclick = openProjectSwitcher;
  $("#newScan").onclick = scanForm;
  if ($("#scanSelect")) {
    $("#scanSelect").onchange = e => load({ ...baseQuery(), scan: e.target.value }, view);
  }
}

function heroSentence(top) {
  const ver = top.version;
  let base;
  if (top.malicious?.length) {
    base = `A malicious package report flags version ${ver}.`;
  } else if (top.driver.kev) {
    base = `CISA lists ${top.driver.cve || "this vulnerability"} as exploited in the wild for version ${ver}.`;
  } else if (top.driver.epss != null) {
    base = `EPSS estimates ${fmtPct(top.driver.epss)} exploitation likelihood in 30 days for version ${ver}.`;
  } else {
    base = `No EPSS estimate is available for version ${ver}. Review the advisory directly.`;
  }
  const before = findScan(selected.before);
  if (before && selected.changes?.new?.includes(0)) {
    return `${base} This match is new since ${fmtShortDate(before.observed_at)}.`;
  }
  return base;
}

function feedWarnings() {
  const warns = [];
  if (report.catalogs) {
    for (const [eco, meta] of Object.entries(report.catalogs)) {
      for (const w of meta.warnings || []) warns.push(`${eco}: ${w}`);
    }
  }
  if (report.feeds) {
    for (const [name, meta] of Object.entries(report.feeds)) {
      for (const w of meta.warnings || []) warns.push(`${name.toUpperCase()}: ${w}`);
    }
  }
  return warns;
}

function renderFindingsPage() {
  const top = report.findings[0];
  const warns = feedWarnings();
  const notices = [];
  if (report.incomplete) {
    notices.push(`<div class="alert"><span><strong>Incomplete scan.</strong> Some inputs, catalogs, or evidence could not be checked. Only complete scans set a baseline.</span>
      <button class="linkAmber" data-tab="Coverage">Review coverage ${icon("arrow")}</button></div>`);
  } else if (warns.length) {
    notices.push(`<div class="alert"><span><strong>Freshness warning.</strong> ${esc(warns[0])}${warns.length > 1 ? ` (+${warns.length - 1} more)` : ""}</span>
      <button class="linkAmber" data-tab="Coverage">Review coverage ${icon("arrow")}</button></div>`);
  }
  if (selected.scope_changed) {
    notices.push(`<div class="alert"><span>Input ecosystems changed since the previous complete scan. Check coverage before interpreting differences.</span>
      <button class="linkAmber" data-tab="Coverage">Review coverage ${icon("arrow")}</button></div>`);
  }

  let heroHtml;
  if (top) {
    heroHtml = `<section class="hero" aria-label="Top recommendation">
      <div class="heroIcon">${icon("shieldAlert")}</div>
      <div class="heroBody">
        <h2>Review ${esc(top.package)} first</h2>
        <p>${esc(heroSentence(top))}</p>
      </div>
      <button class="btnQuiet" id="heroInspect">Inspect evidence ${icon("arrow")}</button>
    </section>`;
  } else {
    const counts = Object.values(report.coverage_counts || {}).reduce((acc, c) => ({
      skipped: acc.skipped + c.skipped,
      uncertain: acc.uncertain + c.uncertain,
      unchecked: acc.unchecked + c.unchecked,
    }), { skipped: 0, uncertain: 0, unchecked: 0 });
    const gap = counts.skipped || counts.uncertain || counts.unchecked;
    heroHtml = `<section class="hero heroCalm" aria-label="Scan summary">
      <div class="heroIcon calm">${icon("check")}</div>
      <div class="heroBody">
        <h2>No matches among checked versions</h2>
        <p>${gap
          ? `${counts.skipped} skipped, ${counts.uncertain} uncertain, and ${counts.unchecked} unchecked item(s) remain in Coverage.`
          : "All supported dependency versions in this scan checked cleanly against the local advisory snapshots."}</p>
      </div>
      <button class="btnQuiet" data-tab="Coverage">Review coverage ${icon("arrow")}</button>
    </section>`;
  }

  const before = findScan(selected.before);
  let changeHtml = "";
  if (before) {
    changeHtml = `<div class="changeBar">
      <div class="changeStats">
        <span>Since ${fmtShortDate(before.observed_at)}</span>
        <button class="changeLink new" data-change="new">${selected.changes.new.length} new</button>
        <span class="changeDot">·</span>
        <button class="changeLink" data-change="persistent">${selected.changes.persistent.length} persistent</button>
        <span class="changeDot">·</span>
        <button class="changeLink" data-change="gone">${selected.changes.gone.length} no longer observed</button>
      </div>
      <button class="linkTeal" data-tab="Scan history">View history ${icon("arrow")}</button>
    </div>`;
  } else if (!report.incomplete) {
    changeHtml = `<div class="changeBar">
      <div class="changeStats"><span>First complete scan</span></div>
      <button class="linkTeal" data-tab="Scan history">View history ${icon("arrow")}</button>
    </div>`;
  }

  const mode = activeGroupMode();
  const activeFilterCount = ["ecosystem", "priority", "kev", "malicious"].filter(k => projFilters[k]).length;

  return `${notices.join("")}${heroHtml}${changeHtml}
    <section class="card" aria-label="Findings list">
      <div class="tableHead">
        <div class="tableTitle">
          <h2>Findings</h2>
          <span class="tag tagCount" id="findingCount">${report.findings.length}</span>
          ${hasDuplicates() ? `<div class="segmented" role="group" aria-label="Grouping mode">
            <button data-group="version" aria-pressed="${mode === "version"}">By version</button>
            <button data-group="all" aria-pressed="${mode === "all"}">All findings</button>
          </div>` : ""}
        </div>
        <div class="tableControls">
          <label class="searchBox">${icon("search")}
            <input type="search" id="findingSearch" aria-label="Search packages or IDs"
              placeholder="Search packages or IDs" value="${esc(projFilters.search)}">
          </label>
          <button class="btn ${filtersOpen || activeFilterCount ? "btnActive" : ""}" id="toggleFilters"
            aria-expanded="${filtersOpen}" aria-controls="filtersPanel">
            ${icon("sliders")}<span>Filters${activeFilterCount ? ` (${activeFilterCount})` : ""}</span>${icon("down")}
          </button>
          <label class="picker">${icon("sort")}<span>${esc({ priority: "Priority", epss: "EPSS", package: "Package" }[projFilters.sort])}</span>${icon("down")}
            <select id="sortFindings" aria-label="Sort findings">
              ${option("priority", "Priority", projFilters.sort === "priority")}
              ${option("epss", "EPSS (highest first)", projFilters.sort === "epss")}
              ${option("package", "Package (A–Z)", projFilters.sort === "package")}
            </select>
          </label>
        </div>
      </div>
      <div id="filtersPanel" class="filtersPanel" ${filtersOpen ? "" : "hidden"}>
        <div class="breakdown" aria-label="Priority breakdown">
          ${data.priorities.map((p, i) => {
            const count = report.findings.filter(f => f.priority === p).length;
            return `<button class="breakdownBtn p${i}" data-quick-prio="${esc(p)}"
              aria-pressed="${projFilters.priority === p}"><i class="dot"></i>${esc(p)}<b>${count}</b></button>`;
          }).join("")}
        </div>
        <div class="filtersRow">
          <label class="picker"><span>${esc(projFilters.ecosystem || "All ecosystems")}</span>${icon("down")}
            <select data-filter="ecosystem" aria-label="Ecosystem">
              ${option("", "All ecosystems", !projFilters.ecosystem)}
              ${option("npm", "npm", projFilters.ecosystem === "npm")}
              ${option("PyPI", "PyPI", projFilters.ecosystem === "PyPI")}
            </select></label>
          <label class="picker"><span>${esc(projFilters.priority || "All priorities")}</span>${icon("down")}
            <select data-filter="priority" aria-label="Priority">
              ${option("", "All priorities", !projFilters.priority)}
              ${data.priorities.map(p => option(p, p, projFilters.priority === p)).join("")}
            </select></label>
          <label class="picker"><span>${esc(projFilters.kev ? `KEV: ${projFilters.kev}` : "KEV status")}</span>${icon("down")}
            <select data-filter="kev" aria-label="KEV status">
              ${option("", "All KEV states", !projFilters.kev)}
              ${["Listed", "Not listed", "Unknown"].map(v => option(v, v, projFilters.kev === v)).join("")}
            </select></label>
          <label class="picker"><span>${esc(projFilters.malicious ? `Malicious: ${projFilters.malicious}` : "Malicious")}</span>${icon("down")}
            <select data-filter="malicious" aria-label="Malicious report">
              ${option("", "All", !projFilters.malicious)}
              ${["Yes", "No"].map(v => option(v, v, projFilters.malicious === v)).join("")}
            </select></label>
          <button class="btn" id="resetFilters">${icon("reset")}Reset filters</button>
        </div>
      </div>
      <div id="rowsContainer"></div>
      <div class="cardFoot">
        <span>${hasDuplicates() && mode === "version"
          ? "Open a version to inspect its individual advisories and dependency paths."
          : `${data.demo ? "Fictional demo data. " : ""}A version match alone cannot establish installation or compromise.`}</span>
      </div>
    </section>`;
}

function bindFindingsEvents() {
  if ($("#heroInspect")) $("#heroInspect").onclick = () => openFindingDrawer([0]);
  $("#findingSearch").oninput = e => { projFilters.search = e.target.value; drawFindingRows(); };
  $("#toggleFilters").onclick = () => {
    filtersOpen = !filtersOpen;
    $("#filtersPanel").hidden = !filtersOpen;
    $("#toggleFilters").setAttribute("aria-expanded", String(filtersOpen));
    $("#toggleFilters").classList.toggle("btnActive", filtersOpen || ["ecosystem", "priority", "kev", "malicious"].some(k => projFilters[k]));
  };
  $("#sortFindings").onchange = e => {
    projFilters.sort = e.target.value;
    e.target.parentElement.querySelector("span").textContent = { priority: "Priority", epss: "EPSS", package: "Package" }[projFilters.sort];
    drawFindingRows();
  };
  for (const sel of $$("[data-filter]")) {
    sel.onchange = () => {
      const key = sel.dataset.filter;
      projFilters[key] = sel.value;
      render();
    };
  }
  for (const btn of $$("[data-quick-prio]")) {
    btn.onclick = () => {
      const val = btn.dataset.quickPrio;
      projFilters.priority = projFilters.priority === val ? "" : val;
      render();
    };
  }
  for (const btn of $$("[data-group]")) {
    btn.onclick = () => { groupMode = btn.dataset.group; render(); };
  }
  $("#resetFilters").onclick = () => {
    projFilters = { search: "", ecosystem: "", priority: "", kev: "", malicious: "", sort: "priority" };
    render();
    $("#findingSearch")?.focus();
  };
  drawFindingRows();
}

function matchingFindings() {
  const term = projFilters.search.trim().toLowerCase();
  const newSet = new Set(selected.changes?.new || []);
  const items = [];
  report.findings.forEach((f, idx) => {
    if (projFilters.ecosystem && f.ecosystem !== projFilters.ecosystem) return;
    if (projFilters.priority && f.priority !== projFilters.priority) return;
    if (projFilters.kev && fmtKev(f.driver.kev) !== projFilters.kev) return;
    if (projFilters.malicious && (f.malicious.length ? "Yes" : "No") !== projFilters.malicious) return;
    let matchedIds = [];
    if (term) {
      const ids = Array.from(new Set([f.group, ...f.sources.flatMap(s => [s.id, ...(s.aliases || [])])]));
      const hay = [f.package, f.version, f.ecosystem, ...ids].join(" ").toLowerCase();
      if (!hay.includes(term)) return;
      matchedIds = ids.filter(id => id.toLowerCase().includes(term));
    }
    const state = selected.changes ? (newSet.has(idx) ? "new" : "persistent") : (report.incomplete ? "excluded" : "baseline");
    items.push({ f, idx, state, matchedIds });
  });

  if (projFilters.sort === "epss") {
    items.sort((a, b) => (b.f.driver.epss ?? -1) - (a.f.driver.epss ?? -1) || a.idx - b.idx);
  } else if (projFilters.sort === "package") {
    items.sort((a, b) => a.f.package.localeCompare(b.f.package) || a.f.version.localeCompare(b.f.version) || a.idx - b.idx);
  }
  return items;
}

function evidenceInline(f) {
  if (f.malicious?.length) {
    return `<span class="evidenceText">This version appears in a malicious package report.</span>`;
  }
  if (f.driver.kev) {
    return `<span class="evidenceText">CISA lists this vulnerability as exploited.</span>`;
  }
  if (f.driver.epss != null) {
    const width = Math.max(4, Math.min(100, Math.round(f.driver.epss * 100)));
    return `<span class="evidenceText">EPSS estimate</span>
      <span class="epssTrack" aria-hidden="true"><span class="epssFill" style="width:${width}%"></span></span>
      <span class="epssPct">${fmtPct(f.driver.epss)}</span>`;
  }
  return `<span class="evidenceText">No EPSS estimate is available.</span>`;
}

function changePill(state) {
  if (state === "new") return `<span class="tag tagNew">New</span>`;
  if (state === "persistent") return `<span class="tag tagNeutral">Persistent</span>`;
  if (state === "mixed") return `<span class="tag tagMixed">Mixed</span>`;
  if (state === "excluded") return `<span class="tag tagNeutral">Excluded</span>`;
  return `<span class="tag tagNeutral">Baseline</span>`;
}

function drawFindingRows() {
  const items = matchingFindings();
  const mode = activeGroupMode();
  const countEl = $("#findingCount");
  if (countEl) {
    countEl.textContent = items.length === report.findings.length
      ? `${items.length}`
      : `${items.length} of ${report.findings.length}`;
  }
  const container = $("#rowsContainer");
  if (!container) return;

  if (!items.length) {
    const filtered = report.findings.length > 0;
    container.innerHTML = `<div class="emptyState">
      <h3>${filtered ? "No findings match your filters" : "No matches among checked versions"}</h3>
      <p>${filtered ? "Clear your search or filters to see all findings in this scan." : "Check Coverage to inspect skipped, uncertain, or unchecked items."}</p>
      ${filtered ? '<button class="btn" id="emptyReset">' + icon("reset") + "Reset filters</button>" : '<button class="btn" data-tab="Coverage">Review coverage</button>'}
    </div>`;
    if ($("#emptyReset")) $("#emptyReset").onclick = () => {
      projFilters = { search: "", ecosystem: "", priority: "", kev: "", malicious: "", sort: "priority" };
      render();
    };
    return;
  }

  if (mode === "version") {
    const groups = new Map();
    for (const item of items) {
      const key = `${item.f.ecosystem}\0${item.f.package}\0${item.f.version}`;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(item);
    }
    const term = projFilters.search.trim();
    const rowsHtml = Array.from(groups.values()).map(list => {
      const top = list.reduce((best, cur) => priorityIdx(cur.f.priority) < priorityIdx(best.f.priority) ? cur : best, list[0]);
      const states = new Set(list.map(x => x.state));
      const changeState = states.size > 1 ? "mixed" : list[0].state;
      const idsAttr = list.map(x => x.idx).join(",");
      const idHits = term ? Array.from(new Set(list.flatMap(x => x.matchedIds))).slice(0, 4) : [];
      return `<button class="dataRow grouped" data-open-group="${idsAttr}">
        <span class="depCell">
          <span class="depMain"><strong>${esc(top.f.package)}</strong><span class="ver">${esc(top.f.version)}</span>
            ${idHits.length ? `<span class="idMatchRow">${idHits.map(id => `<span class="idChip">${esc(id)}</span>`).join("")}</span>` : ""}
          </span>
          <span class="ecoTag">${esc(top.f.ecosystem)}</span>
        </span>
        <span>${badge(top.f.priority)}</span>
        <span class="matchesCell"><strong>${list.length} finding${list.length === 1 ? "" : "s"}</strong>
          <span class="matchesAction">View advisories</span></span>
        <span>${changePill(changeState)}</span>
        ${icon("next")}
      </button>`;
    }).join("");
    container.innerHTML = `<div class="tableCols grouped">
      <span>Dependency</span><span>Top priority</span><span>Matches</span><span>Change</span><span></span></div>${rowsHtml}`;
    return;
  }

  const rowsHtml = items.map(({ f, idx, state }) => `
    <button class="dataRow" data-open-group="${idx}">
      <span class="depCell">
        <span class="depMain"><strong>${esc(f.package)}</strong><span class="ver">${esc(f.version)}</span></span>
        <span class="ecoTag">${esc(f.ecosystem)}</span>
      </span>
      <span>${badge(f.priority)}</span>
      <span class="evidenceCell">${evidenceInline(f)}</span>
      <span>${changePill(state)}</span>
      ${icon("next")}
    </button>`).join("");
  container.innerHTML = `<div class="tableCols">
    <span>Dependency</span><span>Priority</span><span>Evidence</span><span>Change</span><span></span></div>${rowsHtml}`;
}

function whatToCheck(item) {
  if (item.malicious?.length) {
    return `Trace how ${item.package} entered the project. Check whether version ${item.version} was installed or run. The version match alone cannot tell you that.`;
  }
  if (item.driver.kev) {
    return `Confirm whether ${item.package} is used in a reachable path and review the reported fixed version. A version match does not prove active exploitation in this project.`;
  }
  if (item.driver.epss != null) {
    return `Inspect how ${item.package} reached version ${item.version} via the dependency path below and evaluate any reported fixed versions against your upgrade constraints.`;
  }
  return `No exploit-likelihood score is available yet. Read the upstream advisory directly before deprioritizing this dependency.`;
}

function openDialog(content, { drawer = false, labelId = "dialogTitle" } = {}) {
  lastFocused = document.activeElement;
  lastScrollY = window.scrollY;
  dialog.className = drawer ? "drawer" : "";
  dialog.setAttribute("aria-labelledby", labelId);
  $("#modal").innerHTML = content;
  if ($("#closeDialog")) $("#closeDialog").onclick = () => dialog.close();
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
}

dialog.addEventListener("close", () => {
  if (lastFocused && document.contains(lastFocused)) lastFocused.focus({ preventScroll: true });
  window.scrollTo({ top: lastScrollY, behavior: "instant" });
});

function copyButton(value) {
  return `<button class="copyBtn" data-copy="${esc(value)}" aria-label="Copy ${esc(value)}" title="Copy ID">${icon("copy")}</button>`;
}

function openFindingDrawer(indices, activeIdx = null, sourceReport = null) {
  const activeReport = sourceReport || report;
  const list = indices.map(i => activeReport.findings[i]).filter(Boolean);
  if (!list.length) return;
  const term = projFilters.search.trim().toLowerCase();
  if (activeIdx === null) {
    const matchPos = term ? list.findIndex(f => [f.group, ...f.sources.flatMap(s => [s.id, ...(s.aliases || [])])].join(" ").toLowerCase().includes(term)) : 0;
    activeIdx = matchPos >= 0 ? matchPos : 0;
  }
  const item = list[activeIdx] || list[0];
  const primary = item.sources[0];
  const dep = activeReport.dependencies.find(d => d.ecosystem === item.ecosystem && d.package === item.package && d.version === item.version);
  const fixes = Array.from(new Set(item.sources.flatMap(s => s.matches.flatMap(m => (m.events || []).map(e => e.fixed).filter(Boolean)))));
  const disp = projectDisplay(data.project, activeReport);
  const pubDate = item.sources.map(s => s.published).filter(Boolean).sort().pop();
  const modDate = item.sources.map(s => s.modified).filter(Boolean).sort().pop();
  const osvUrl = !data.demo ? `https://osv.dev/vulnerability/${encodeURIComponent(primary.id)}` : null;

  const switcher = list.length > 1 ? `<div class="drawerPills" role="group" aria-label="Advisories for this version">
    ${list.map((f, i) => {
      const hit = term && [f.group, ...f.sources.flatMap(s => [s.id, ...(s.aliases || [])])].join(" ").toLowerCase().includes(term);
      return `<button class="advTab ${hit ? "matched" : ""}" data-adv-tab="${i}" aria-pressed="${i === activeIdx}">
        <i class="dot p${priorityIdx(f.priority)}"></i>${esc(f.group)}</button>`;
    }).join("")}
  </div>` : "";

  const content = `
    <div class="drawerHead">
      <span class="drawerLabel">${icon("Findings")}<span>Finding details</span></span>
      <button id="closeDialog" class="iconBtn" aria-label="Close finding details">${icon("close")}</button>
    </div>
    <div class="drawerTitleRow">
      <h2 id="dialogTitle">${esc(item.package)}</h2>
      <span class="ver">${esc(item.version)}</span>
      ${badge(item.priority)}
    </div>
    <div class="drawerMeta">
      <span>${esc(item.ecosystem)}</span><span>/</span><span>${esc(disp.name)}</span><span>/</span>
      <span>${fmtDate(activeReport.observed_at)}</span>
      ${data.demo ? '<span class="tag tagDemo">Demo data</span>' : ""}
    </div>
    ${switcher}
    <h3>Why this comes first</h3>
    <p class="drawerText">${esc(item.reason)}${primary?.summary ? `${/[.!?]$/.test(item.reason.trim()) ? "" : "."} ${esc(primary.summary)}` : ""}</p>
    <div class="checkBox">
      <div class="checkBoxTitle">${icon("search")}<span>What to check</span></div>
      <p>${esc(whatToCheck(item))}</p>
    </div>
    <h3>Evidence</h3>
    <div class="evTable">
      <div class="evRow"><span>Advisory ID</span><span class="evVal"><code>${esc(item.group)}</code>${copyButton(item.group)}</span></div>
      ${item.driver.cve && item.driver.cve !== item.group ? `<div class="evRow"><span>Driving CVE</span><span class="evVal"><code>${esc(item.driver.cve)}</code>${copyButton(item.driver.cve)}</span></div>` : ""}
      <div class="evRow"><span>Observed in scan</span><span class="evVal">${fmtDate(activeReport.observed_at)}</span></div>
      <div class="evRow"><span>Source published</span><span class="evVal">${pubDate ? fmtDate(pubDate) : unknownPill()}</span></div>
      <div class="evRow"><span>Source modified</span><span class="evVal">${modDate ? fmtDate(modDate) : unknownPill()}</span></div>
      <div class="evRow"><span>CISA KEV</span><span class="evVal">${item.driver.kev == null ? unknownPill() : esc(fmtKev(item.driver.kev))}</span></div>
      <div class="evRow"><span>EPSS estimate</span><span class="evVal">${item.driver.epss == null ? unknownPill() : `${fmtPct(item.driver.epss)}${item.driver.score_date ? ` (${fmtShortDate(item.driver.score_date)})` : ""}`}</span></div>
      <div class="evRow"><span>CVSS score</span><span class="evVal">${item.driver.cvss ? `${esc(item.driver.cvss.score)} (v${esc(item.driver.cvss.version)})` : unknownPill()}</span></div>
    </div>
    <details>
      <summary>Dependency path and reported fixes</summary>
      <p><strong>Recorded in ${esc(item.ecosystem)}:</strong> ${esc(activeReport.inputs[item.ecosystem] || "Local manifest")}</p>
      <p><strong>Paths:</strong><br>${dep?.paths?.length ? dep.paths.map(esc).join("<br>") : "Root / direct entry"}</p>
      <p><strong>Reported fixed versions:</strong> ${fixes.length ? fixes.map(esc).join(", ") : "None listed in the matching evidence."} Check each affected interval before assuming a fix.</p>
    </details>
    <div class="drawerFoot">
      <div>${osvUrl
        ? `<a href="${esc(osvUrl)}" target="_blank" rel="noopener noreferrer">Open advisory on OSV.dev ${icon("link")}</a>`
        : "<span>Source link unavailable in this demo example.</span>"}</div>
      <span>${icon("info")} Unknown scores do not imply low risk.</span>
    </div>`;

  const alreadyOpen = dialog.open && dialog.classList.contains("drawer");
  if (alreadyOpen) {
    $("#modal").innerHTML = content;
    if ($("#closeDialog")) $("#closeDialog").onclick = () => dialog.close();
  } else {
    openDialog(content, { drawer: true });
  }
  for (const tab of $$("[data-adv-tab]")) {
    tab.onclick = () => openFindingDrawer(indices, Number(tab.dataset.advTab), activeReport);
  }
}

function openProjectSwitcher() {
  const candidates = [
    { id: "", name: "Atlas Checkout", sub: "Fictional demo", active: data.demo, iconName: "box" },
    ...data.projects.map(id => {
      const disp = projectDisplay(id);
      return { id, name: disp.name, sub: disp.sub || id, active: !data.demo && data.project === id, iconName: "file" };
    }),
  ];
  openDialog(`
    <div class="drawerHead">
      <h2 id="dialogTitle">Switch project</h2>
      <button id="closeDialog" class="iconBtn" aria-label="Close project switcher">${icon("close")}</button>
    </div>
    <label class="searchBox" style="max-width:none;width:100%">${icon("search")}
      <input type="search" id="projFilter" placeholder="Find a project" aria-label="Find a project">
    </label>
    <div class="projList" id="projList"></div>`);

  const drawList = term => {
    const q = term.trim().toLowerCase();
    const rows = candidates.filter(c => !q || `${c.name} ${c.sub} ${c.id}`.toLowerCase().includes(q));
    $("#projList").innerHTML = rows.length ? rows.map(c => `
      <button class="projOption ${c.active ? "active" : ""}" data-pick-project="${esc(c.id)}" title="${esc(c.id || "Atlas Checkout demo")}">
        <span class="projOptionLeft">${icon(c.iconName)}<span><strong>${esc(c.name)}</strong><small>${esc(c.sub)}</small></span></span>
        ${c.active ? icon("check") : ""}
      </button>`).join("") : `<p class="drawerText" style="padding:12px 0">No matching projects.</p>`;
    for (const btn of $$("[data-pick-project]")) {
      btn.onclick = () => {
        dialog.close();
        const pid = btn.dataset.pickProject;
        load(pid ? { project: pid } : { demo: 1 }, "Findings");
      };
    }
  };
  drawList("");
  $("#projFilter").oninput = e => drawList(e.target.value);
  $("#projFilter").focus();
}

async function openChangeList(key) {
  const indices = selected.changes?.[key] || [];
  let srcReport = report;
  if (key === "gone") {
    try { srcReport = (await api("/data?" + new URLSearchParams({ ...baseQuery(), scan: selected.before }))).report; }
    catch (error) { openDialog(`<div class="drawerHead"><h2 id="dialogTitle">Unavailable</h2><button id="closeDialog" class="iconBtn">${icon("close")}</button></div><p>${esc(error.message)}</p>`); return; }
  }
  openDialog(`
    <div class="drawerHead">
      <h2 id="dialogTitle">${esc(STATES[key])}</h2>
      <button id="closeDialog" class="iconBtn" aria-label="Close">${icon("close")}</button>
    </div>
    <p class="drawerText">Compared with ${fmtTime(findScan(selected.before).observed_at)}.${key === "gone" ? " A change in inputs or advisory data can also explain a disappearance." : ""}</p>
    ${indices.map(i => {
      const f = srcReport.findings[i];
      if (!f) return "";
      return `<button class="changeItem" data-change-idx="${i}">
        <span><strong>${esc(f.package)}</strong> <span class="ver">${esc(f.version)}</span><small>${esc(f.ecosystem)} · ${esc(f.group)}</small></span>
        ${badge(f.priority)}</button>`;
    }).join("") || '<p class="drawerText">No findings in this group.</p>'}`, { drawer: true });
  for (const btn of $$("[data-change-idx]")) {
    btn.onclick = () => {
      const idx = Number(btn.dataset.changeIdx);
      openFindingDrawer([idx], null, srcReport);
    };
  }
}

function renderHistoryPage() {
  const rows = data.scans.slice().reverse().map(s => `
    <button class="historyRow ${s === selected ? "active" : ""}" data-scan="${esc(s.scan_id)}">
      <span><strong>${fmtTime(s.observed_at)}</strong>
        <small>${esc(s.project_type)} · ${s.incomplete ? "Incomplete · Excluded from baseline" : s.before ? "Complete" : "First complete scan"}${s === selected ? " · Selected" : ""}</small>
      </span>
      ${s.incomplete
        ? '<span class="historyExcluded">Excluded from comparisons</span>'
        : data.priorities.map((p, i) => `<span class="historyCount p${i}"><strong>${s.counts[p]}</strong><span>${esc(p)}</span></span>`).join("")}
      ${icon("next")}
    </button>`).join("");
  return `<section class="card">
      <div class="tableHead"><div class="tableTitle"><h2>Scan history</h2><span class="tag tagCount">${data.scans.length}</span></div></div>
      ${rows}
    </section>
    ${selected.before ? `<section class="card cardPad">
      <h2>Changes on ${fmtDate(report.observed_at)}</h2>
      <p class="drawerText" style="margin-top:6px">Compared with ${fmtTime(findScan(selected.before).observed_at)}. A version may disappear when an input or advisory changes; this alone cannot confirm a fix.</p>
      <div style="display:flex;gap:10px;flex-wrap:wrap">
        ${Object.entries(STATES).map(([key, label]) => `<button class="btn" data-change="${key}">${esc(label)} · ${selected.changes[key].length}${icon("next")}</button>`).join("")}
      </div>
    </section>` : ""}`;
}

function renderCoveragePage() {
  const panels = Object.entries(report.coverage_counts).map(([name, counts]) => `
    <section class="card cardPad">
      <h2>${esc(name)} coverage</h2>
      <p style="font-size:13px;color:var(--muted);margin-top:4px;overflow-wrap:anywhere">${esc(report.inputs[name])}</p>
      <div class="covCounts">
        ${["checked", "uncertain", "unchecked", "skipped"].map(k => `<div><b>${counts[k]}</b><span>${k}</span></div>`).join("")}
      </div>
      ${counts.versions ? "" : '<p style="margin-top:12px;color:var(--amber-fg);font-size:13px">No supported versions in this input.</p>'}
      ${report.skipped.filter(s => s.ecosystem === name).map(s => `<p style="margin-top:8px;color:var(--amber-fg);font-size:13px">Skipped ${esc(s.path)} · ${esc(s.reason)}</p>`).join("")}
    </section>`).join("");
  const sources = [
    ...Object.entries(report.catalogs).map(([name, meta]) => [`OSV ${name}`, meta]),
    ["CISA KEV", report.feeds.kev],
    ["FIRST EPSS", report.feeds.epss],
  ];
  return `<div class="covGrid">${panels}</div>
    <section class="card cardPad">
      <h2>Sources at scan time</h2>
      <p style="font-size:13.5px;color:var(--muted);margin:6px 0 12px">Observed ${fmtTime(report.observed_at)} · ${esc(report.coverage)} · ${esc(report.policy)}</p>
      ${sources.map(([label, m]) => `<div class="sourceRow">
        <strong>${esc(label)}</strong>
        <span>Collected ${fmtTime(m.collected)}</span>
        <span>${label.startsWith("OSV") ? `Last checked ${fmtTime(m.checked)}` : `Snapshot ${fmtDate(m.date)}`}</span>
        ${(m.warnings || []).map(w => `<span class="sourceWarn">${esc(w)}</span>`).join("")}
      </div>`).join("")}
    </section>
    <section class="card cardPad">
      <h2>Recorded versions (${report.dependencies.length})</h2>
      <p style="font-size:13.5px;color:var(--muted);margin:6px 0 12px">Only listed versions are checked. Uncertain means some evidence could not be evaluated. Unchecked means a catalog was unavailable.</p>
      ${report.dependencies.map(d => `<details>
        <summary>${esc(d.ecosystem)} · <strong>${esc(d.package)}</strong> <span class="ver">${esc(d.version)}</span> · ${esc(d.status)} · ${d.matches} match${d.matches === 1 ? "" : "es"}</summary>
        <p>${(d.paths || []).map(esc).join(", ")}</p>
        ${(d.warnings || []).map(w => `<p style="color:var(--amber-fg)">${esc(w)}</p>`).join("")}
      </details>`).join("")}
    </section>`;
}

/* Ecosystem workspace (preserved & aligned with shell; full R2 polish next) */
function renderEcoHeader() {
  const counts = ecoData?.meta?.counts;
  $("#project").innerHTML = `
    <div class="headIdentity">
      <div class="titleRow">
        <h1 class="plainTitle">${esc(view)}</h1>
        ${ecoData?.demo ? '<span class="tag tagDemo">Demo data</span>' : ""}
      </div>
      <div class="metaLine">
        ${counts ? `${icon("MCP & AI watchlist")}<span>${counts.packages} tracked packages</span>
          <span class="metaSep">·</span><span>${counts.findings} advisory matches</span>
          <span class="metaSep">·</span><span>Updated ${fmtTime(ecoData.meta.collected)}</span>` : "Loading watchlist…"}
      </div>
    </div>
    <div class="headActions">
      <button class="btn btnViolet" id="reloadEco">${icon("reset")}Reload</button>
    </div>`;
  $("#reloadEco").onclick = () => loadWatchlist();
}

function renderWatchlist() {
  const total = ecoData.meta.counts.findings;
  const shown = ecoData.findings.length;
  const f = ecoFilters;
  const maxDeps = Math.max(1, ...ecoData.packages.slice(0, 6).map(p => p.dependent_count));
  const shared = ecoData.packages.slice(0, 6).map(p => `
    <div>
      <div class="barItemHead"><strong>${esc(p.package)}</strong><span>${p.dependent_count}</span></div>
      <div class="barTrack"><div class="barFill" style="width:${Math.round((p.dependent_count / maxDeps) * 100)}%"></div></div>
    </div>`).join("");

  const rows = ecoData.findings.map((item, i) => `
    <button class="dataRow ecoRow" data-eco-idx="${i}">
      <span class="depCell">
        <span class="depMain"><strong>${esc(item.package)}</strong>
          <span class="depSub">${esc(item.ecosystem)} · ${esc(item.categories.join(", "))}</span></span>
      </span>
      <span>${badge(item.priority)}</span>
      <span class="evidenceCell">${esc(item.malicious?.length ? "Package report" : item.kev ? "CISA KEV" : item.epss != null ? `EPSS ${fmtPctPrecise(item.epss)}` : "Unknown")}</span>
      <span class="ecoColPub">${item.published_at ? fmtDate(item.published_at) : "Unknown"}</span>
      ${icon("next")}
    </button>`).join("");

  return `<div class="alertViolet">${icon("info")}<span><strong>Package alerts only.</strong> Scan your project to check whether a listed version matches an advisory.</span></div>
    <div class="ecoGrid">
      <section class="card">
        <div class="tableHead">
          <h2>Package advisories</h2>
          <span class="tag tagCount">${shown}${shown < total ? ` of ${total} shown` : " shown"}</span>
        </div>
        <div class="ecoFilters">
          <label class="searchBox">${icon("search")}<input type="search" id="ecoQ" placeholder="Search packages, CVEs or advisories" value="${esc(f.q)}"></label>
          <label class="picker"><span>${esc(f.category === "all" ? "All categories" : f.category)}</span>${icon("down")}
            <select id="ecoCat">${[["all", "All categories"], ["mcp", "MCP"], ["agent", "AI agent"], ["runtime", "Runtime"]].map(([k, l]) => option(k, l, f.category === k)).join("")}</select></label>
          <label class="picker"><span>${esc(f.ecosystem === "all" ? "All ecosystems" : f.ecosystem)}</span>${icon("down")}
            <select id="ecoEco">${[["all", "All ecosystems"], ["npm", "npm"], ["PyPI", "PyPI"]].map(([k, l]) => option(k, l, f.ecosystem === k)).join("")}</select></label>
          <label class="picker"><span>${esc(f.priority === "all" ? "All priorities" : f.priority)}</span>${icon("down")}
            <select id="ecoPrio">${option("all", "All priorities", f.priority === "all")}${ecoData.meta.priorities.map(p => option(p, p, f.priority === p)).join("")}</select></label>
          <input class="btn" id="ecoSince" type="date" aria-label="Published since" value="${esc(f.since)}">
          <label class="picker"><span>${esc({ priority: "Priority", recent: "Newest", popular: "Most shared" }[f.sort])}</span>${icon("down")}
            <select id="ecoSort">${[["priority", "Priority"], ["recent", "Newest"], ["popular", "Most shared"]].map(([k, l]) => option(k, l, f.sort === k)).join("")}</select></label>
        </div>
        <div class="tableCols ecoCols"><span>Package</span><span>Priority</span><span>Evidence</span><span>Published</span><span></span></div>
        ${rows || '<div class="emptyState"><h3>No advisories match</h3><p>Adjust your search or filters.</p></div>'}
      </section>
      <aside class="card sharedCard">
        <h2>Shared packages</h2>
        <p>How many of the ${ecoData.meta.counts.by_role.anchor || 0} core packages depend on each library?</p>
        <div class="barList">${shared || '<p>No shared packages.</p>'}</div>
        <div class="sharedFoot">
          <button class="linkViolet" data-tab="Shared packages" style="justify-content:flex-start">Explore shared packages ${icon("arrow")}</button>
          <small>${ecoData.meta.counts.by_role.shared_dependency || 0} shared dependencies tracked.</small>
        </div>
      </aside>
    </div>`;
}

function renderSharedPackages() {
  const q = sharedFilters.q.trim().toLowerCase();
  const rows = ecoData.packages.filter(p => {
    if (sharedFilters.category !== "all" && !p.categories.includes(sharedFilters.category)) return false;
    if (sharedFilters.ecosystem !== "all" && p.ecosystem !== sharedFilters.ecosystem) return false;
    if (q && !p.package.toLowerCase().includes(q)) return false;
    return true;
  });
  return `<div class="alertViolet">${icon("info")}<span><strong>Ecosystem dependency list.</strong> Shows tracked core packages and shared runtime dependencies.</span></div>
    <section class="card">
      <div class="tableHead">
        <h2>Shared packages</h2>
        <span class="tag tagCount">${rows.length} shown</span>
      </div>
      <div class="ecoFilters">
        <label class="searchBox">${icon("search")}<input type="search" id="sharedQ" placeholder="Search package name" value="${esc(sharedFilters.q)}"></label>
        <label class="picker"><span>${esc(sharedFilters.category === "all" ? "All categories" : sharedFilters.category)}</span>${icon("down")}
          <select id="sharedCat">${[["all", "All categories"], ["mcp", "MCP"], ["agent", "AI agent"], ["runtime", "Runtime"]].map(([k, l]) => option(k, l, sharedFilters.category === k)).join("")}</select></label>
        <label class="picker"><span>${esc(sharedFilters.ecosystem === "all" ? "All ecosystems" : sharedFilters.ecosystem)}</span>${icon("down")}
          <select id="sharedEco">${[["all", "All ecosystems"], ["npm", "npm"], ["PyPI", "PyPI"]].map(([k, l]) => option(k, l, sharedFilters.ecosystem === k)).join("")}</select></label>
      </div>
      <div class="sharedCols"><span>Package</span><span>Eco</span><span>Role</span><span>Used by</span><span>Downloads</span><span>Advisories</span></div>
      ${rows.map(p => `<div class="sharedRow">
        <span><strong>${esc(p.package)}</strong><span class="depSub">${esc(p.categories.join(", "))}</span></span>
        <span>${esc(p.ecosystem)}</span>
        <span>${esc(p.role.replace("_", " "))}</span>
        <span>${p.dependent_count} core</span>
        <span>${p.monthly_downloads == null ? unknownPill() : esc(fmtDownloads(p.monthly_downloads))}</span>
        <span>${p.advisory_count}</span>
      </div>`).join("") || '<div class="emptyState"><h3>No packages match</h3></div>'}
    </section>`;
}

function bindWatchlistFilters() {
  for (const [id, key] of [["ecoCat", "category"], ["ecoEco", "ecosystem"], ["ecoPrio", "priority"], ["ecoSort", "sort"], ["ecoSince", "since"]]) {
    const el = $("#" + id);
    if (el) el.onchange = () => { ecoFilters[key] = el.value; loadWatchlist(); };
  }
  const q = $("#ecoQ");
  if (q) q.onkeydown = e => { if (e.key === "Enter") { ecoFilters.q = q.value; loadWatchlist(); } };
}

function bindSharedFilters() {
  const q = $("#sharedQ");
  if (q) q.oninput = () => { sharedFilters.q = q.value; render(); $("#sharedQ")?.focus(); };
  if ($("#sharedCat")) $("#sharedCat").onchange = e => { sharedFilters.category = e.target.value; render(); };
  if ($("#sharedEco")) $("#sharedEco").onchange = e => { sharedFilters.ecosystem = e.target.value; render(); };
}

function openEcoDrawer(item) {
  openDialog(`
    <div class="drawerHead">
      <span class="drawerLabel" style="color:var(--violet)">${icon("MCP & AI watchlist")}<span>Watchlist advisory</span></span>
      <button id="closeDialog" class="iconBtn" aria-label="Close advisory details">${icon("close")}</button>
    </div>
    <div class="drawerTitleRow">
      <h2 id="dialogTitle">${esc(item.package)}</h2>
      ${badge(item.priority)}
    </div>
    <div class="drawerMeta">
      <span>${esc(item.ecosystem)}</span><span>/</span><span>${esc(item.categories.join(", "))}</span>
      ${ecoData.demo ? '<span class="tag tagDemo">Demo data</span>' : ""}
    </div>
    <h3>Why track this package?</h3>
    <p class="drawerText">${esc(item.reason)}${item.summary ? ` ${esc(item.summary)}` : ""}</p>
    <div class="evTable">
      <div class="evRow"><span>Advisory ID</span><span class="evVal"><code>${esc(item.group_id)}</code>${copyButton(item.group_id)}</span></div>
      <div class="evRow"><span>Published</span><span class="evVal">${item.published_at ? fmtDate(item.published_at) : unknownPill()}</span></div>
      <div class="evRow"><span>Observed</span><span class="evVal">${fmtDate(item.observed_at)}</span></div>
      <div class="evRow"><span>Used by core packages</span><span class="evVal">${item.dependent_count}</span></div>
      <div class="evRow"><span>Monthly downloads</span><span class="evVal">${item.monthly_downloads == null ? unknownPill() : esc(fmtDownloads(item.monthly_downloads))}</span></div>
      <div class="evRow"><span>CISA KEV</span><span class="evVal">${item.kev == null ? unknownPill() : esc(fmtKev(item.kev))}</span></div>
      <div class="evRow"><span>EPSS estimate</span><span class="evVal">${item.epss == null ? unknownPill() : fmtPctPrecise(item.epss)}</span></div>
      <div class="evRow"><span>CVSS score</span><span class="evVal">${item.cvss_score != null ? `${esc(item.cvss_score)} (v${esc(item.cvss_version)})` : unknownPill()}</span></div>
    </div>
    <div class="drawerFoot">
      <div>${!ecoData.demo && item.source_url
        ? `<a href="${esc(item.source_url)}" target="_blank" rel="noopener noreferrer">Open advisory on OSV.dev ${icon("link")}</a>`
        : "<span>Source link unavailable in this demo example.</span>"}</div>
      <span>${icon("info")} Package alert only. Scan your project to verify exposure.</span>
    </div>`, { drawer: true });
}

function guide() {
  openDialog(`
    <div class="drawerHead">
      <h2 id="dialogTitle">How ranking works</h2>
      <button id="closeDialog" class="iconBtn" aria-label="Close guide">${icon("close")}</button>
    </div>
    <p class="drawerText">ChainPulse orders findings by evidence so you know what to inspect first. A version match alone cannot establish installation, runtime reachability, or compromise.</p>
    <div class="evTable">
      <div class="evRow"><span>${badge("Malicious")}</span><span class="evVal">OpenSSF MAL report via OSV</span></div>
      <div class="evRow"><span>${badge("Known exploited")}</span><span class="evVal">Listed in CISA KEV catalog</span></div>
      <div class="evRow"><span>${badge("High")}</span><span class="evVal">EPSS estimate ≥ 10% (30-day)</span></div>
      <div class="evRow"><span>${badge("Medium")}</span><span class="evVal">EPSS estimate ≥ 1% and &lt; 10%</span></div>
      <div class="evRow"><span>${badge("Review")}</span><span class="evVal">Exploit likelihood is unknown</span></div>
      <div class="evRow"><span>${badge("Low")}</span><span class="evVal">EPSS estimate &lt; 1%</span></div>
    </div>
    <p class="drawerText">Ties within a band break by highest CVSS vector score, then exact EPSS. EPSS measures population-level exploitation likelihood, not your project's chance of compromise. Unknown scores never imply low risk.</p>`, { drawer: true });
}

function scanForm() {
  openDialog(`
    <div class="drawerHead">
      <h2 id="dialogTitle">New scan</h2>
      <button id="closeDialog" class="iconBtn" aria-label="Close new scan form">${icon("close")}</button>
    </div>
    <p class="drawerText">Select one or both manifest files. Scans run locally against your saved catalogs and never install packages.</p>
    <form id="scanForm">
      <label>Project name
        <input name="project" required maxlength="128" placeholder="my-app" value="${data?.demo ? "" : esc(data?.project || "")}">
        <small>Reuse the same name to compare scans over time.</small>
      </label>
      <label>npm · package-lock.json (v3)
        <input type="file" name="package-lock.json" accept=".json">
      </label>
      <label>PyPI · requirements.txt (exact pins)
        <input type="file" name="requirements.txt" accept=".txt">
      </label>
      <small>UTF-8 files · 16 MiB request limit. Use the CLI for larger files.</small>
      <p class="formError" role="alert" id="scanError"></p>
      <button class="btn btnPrimary" type="submit" style="width:100%">${icon("plus")}Run scan</button>
    </form>`);
  const form = $("#scanForm");
  form.onsubmit = async event => {
    event.preventDefault();
    const btn = form.querySelector("button[type=submit]");
    const err = $("#scanError");
    btn.disabled = true;
    err.textContent = "";
    try {
      const payload = { project: form.elements.project.value.trim() };
      for (const input of form.querySelectorAll("input[type=file]")) {
        const file = input.files[0];
        if (!file) continue;
        if (file.size > 16 * 1024 * 1024) throw new Error("File too large. Use the CLI for this scan.");
        payload[input.name] = new TextDecoder("utf-8", { fatal: true }).decode(await file.arrayBuffer());
      }
      if (Object.keys(payload).length < 2) throw new Error("Choose at least one file.");
      const saved = await api("/scan", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      dialog.close();
      await load(saved, "Findings");
    } catch (error) {
      err.textContent = error.message;
    } finally {
      btn.disabled = false;
    }
  };
}

// Global event wiring
$("#guide").innerHTML = `${icon("Guide")}<span>Guide</span>`;
$("#guide").onclick = guide;
$("#lockIcon").innerHTML = icon("lock");
menuToggle.innerHTML = icon("menu");
menuToggle.onclick = () => setNavOpen(!sidebar.classList.contains("open"));
navBackdrop.onclick = () => setNavOpen(false);
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && sidebar.classList.contains("open")) setNavOpen(false);
});
document.addEventListener("click", async event => {
  const copy = event.target.closest("[data-copy]");
  if (copy) {
    const val = copy.dataset.copy;
    try { await navigator.clipboard.writeText(val); }
    catch { /* Clipboard unavailable; silently skip */ }
    copy.innerHTML = '<span class="copyDone">Copied</span>';
    setTimeout(() => { if (document.contains(copy)) copy.innerHTML = icon("copy"); }, 1400);
    return;
  }
  const btn = event.target.closest("button");
  if (!btn) return;
  const d = btn.dataset;
  if (d.action === "guide") { guide(); return; }
  if (d.tab) {
    setNavOpen(false);
    view = d.tab;
    if (isEcoView() && !ecoData) { render(); loadWatchlist(); return; }
    render();
    return;
  }
  if (d.scan && data) { load({ ...baseQuery(), scan: d.scan }, view); return; }
  if (d.openGroup != null) { openFindingDrawer(d.openGroup.split(",").map(Number)); return; }
  if (d.ecoIdx != null && ecoData) { openEcoDrawer(ecoData.findings[Number(d.ecoIdx)]); return; }
  if (d.change && selected) { openChangeList(d.change); return; }
});

load({}, "Findings");
