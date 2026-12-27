"use strict";
const $ = selector => document.querySelector(selector);
const paths = {
  Findings: "M8 5h13M8 12h13M8 19h13M3 5h.1M3 12h.1M3 19h.1",
  filter: "M3 7h5M12 7h9M3 17h10M17 17h4M8 7a2 2 0 1 1 4 0 2 2 0 1 1-4 0M13 17a2 2 0 1 1 4 0 2 2 0 1 1-4 0",
  sort: "M7 20V4m-4 4 4-4 4 4M17 4v16m4-4-4 4-4-4",
  flask: "M9 3h6m-5 0v7L4 19q-1 2 2 2h12q3 0 2-2l-6-9V3M8 14h8",
  alert: "M12 2l8 3v6q0 7-8 11-8-4-8-11V5zM12 7v5m0 3v.1",
  copy: "M9 9h12v12H9zM5 15H3V3h12v2",
  "Scan history": "M3 11a9 9 0 1 1 2 7M3 4v7h6M12 7v6l3 2",
  Coverage: "M12 2l8 3v6q0 7-8 11-8-4-8-11V5zM8 12l3 3 5-6",
  Ecosystem: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 5 2l-2 2v1M12 17h.01",
  scan: "M3 8V5q0-2 2-2h3M16 3h3q2 0 2 2v3M3 16v3q0 2 2 2h3M16 21h3q2 0 2-2v-3M2 12h20",
  down: "M6 9l6 6 6-6", next: "M9 6l6 6-6 6", arrow: "M4 12h16m-6-6 6 6-6 6",
  calendar: "M4 5h16v16H4zM4 10h16M8 3v4M16 3v4",
  check: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M7 12l3 3 7-7",
  plus: "M5 12h14M12 5v14", minus: "M5 12h14", equal: "M5 9h14M5 15h14",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6",
  close: "M6 6l12 12M6 18 18 6", reset: "M4 10a8.5 8.5 0 1 1 1 7M4 4v6h6",
  box: "M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5",
  link: "M10 5H4v15h15v-6M13 4h7v7M20 4 10 14",
};
const icon = name => `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name]}"/></svg>`;
const esc = value => String(value ?? "Unknown").replace(/[&<>"']/g, c =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);
const validDate = stamp => typeof stamp === "string" && Number.isFinite(Date.parse(stamp));
const date = stamp => validDate(stamp) ? new Date(stamp).toLocaleDateString("en-US",
  {month:"short", day:"numeric", year:"numeric", timeZone:"UTC"}) : "Unknown";
const time = stamp => validDate(stamp) && stamp.includes("T") ?
  date(stamp) + " · " + new Date(stamp).toISOString().slice(11,19) + " UTC" : date(stamp);
const percent = p => p == null ? "Unknown" : Number((100*p).toPrecision(4)) + "%";
const kev = listed => listed == null ? "Unknown" : listed ? "Listed" : "Not listed";
const tabs = ["Findings", "Scan history", "Coverage", "Ecosystem"];
const dialog = $("dialog");
let data, report, selected, view = tabs[0], request = 0;
let filters = {};
let ecoData = null, ecoFilters = {category:"all", ecosystem:"all", priority:"all", sort:"priority", q:"", since:""};
const findScan = id => data.scans.find(row => row.scan_id === id);
const color = priority => "p" + data.priorities.indexOf(priority);
const badge = priority => `<span class="badge ${color(priority)}"><i></i>${esc(priority)}</span>`;
const option = (key, label, active) =>
  `<option value="${esc(key)}" ${active ? "selected" : ""}>${esc(label)}</option>`;
const query = () => data.demo ? {demo:1} : {project:data.project};

async function api(url, options) {
  const response = await fetch(url, options);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}

async function load(params = {}, nextView = tabs[0]) {
  const id = ++request;
  $("#error").hidden = true;
  try {
    const result = await api("/data?" + new URLSearchParams(params));
    if (id !== request) return;
    if (data?.demo !== result.demo) ecoData = null;
    data = result;
    report = data.report;
    selected = report && findScan(report.scan_id);
    filters = {};
    view = nextView;
    render();
    window.scrollTo(0, 0);
  } catch (error) {
    if (id !== request) return;
    $("#error").hidden = false;
    $("#error").innerHTML = `Could not load the scan. ${esc(error.message)}
      ${report ? "Still showing "+time(report.observed_at)+"." : ""} <button class="text">Retry</button>`;
    $("#error button").onclick = () => load(params, nextView);
    if (!data) $("#page").textContent = "";
    else render();
  }
}

const isEcosystem = () => view === "Ecosystem";
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
const uuid = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i;
const shortDate = stamp => new Date(stamp).toLocaleDateString("en-US",
  {month:"short", day:"numeric", timeZone:"UTC"});
const countOf = key => Object.values(report.coverage_counts).reduce((sum, row) => sum + row[key], 0);

function projectLabel(id) {
  if (!uuid.test(id)) return id;
  let size = 6;
  while (size < id.length && data.projects.some(other => other !== id && other.endsWith(id.slice(-size)))) size++;
  const inputs = id === report?.project_id ? Object.values(report.inputs) : [];
  const name = inputs.length === 1 ? inputs[0].split(/[\\/]/).pop() : "Unnamed project";
  return `${name} · ${id.slice(-size)}`;
}

function setupNavigation() {
  const button = tab => `<button data-tab="${tab}">${icon(tab)}${tab === "Ecosystem" ? "MCP & AI watchlist" : tab}</button>`;
  $("nav").innerHTML = `<div><h2>My project</h2>${tabs.slice(0,3).map(button).join("")}</div>
    <div><h2>Ecosystem</h2>${button("Ecosystem")}</div>`;
  const menu = $("#menu");
  menu.onclick = () => menu.setAttribute("aria-expanded", String(menu.getAttribute("aria-expanded") !== "true"));
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && menu.getAttribute("aria-expanded") === "true") {
      menu.setAttribute("aria-expanded", "false");
      menu.focus();
    }
  });
  const dismiss = event => {
    if (!event.target.closest("nav, #menu")) menu.setAttribute("aria-expanded", "false");
  };
  document.addEventListener("click", dismiss);
  document.addEventListener("focusin", dismiss);
}

function render() {
  for (const button of document.querySelectorAll("nav button")) {
    button.setAttribute("aria-current", view === button.dataset.tab ? "page" : "false");
  }
  document.title = `ChainPulse · ${view}`;
  if (isEcosystem()) {
    $("footer").textContent = ecoData?.demo ? "Fictional watchlist data." : "";
    $("#project").innerHTML = `<div class="identity"><div class="line">
      <h1>MCP &amp; AI Agent Watchlist</h1>
      ${ecoData?.demo ? '<span class="demo">Demo data</span>' : ""}</div>
      <div class="meta">${ecoData ? `${icon("box")}${ecoData.meta.counts.packages} tracked packages
        <span>·</span> ${ecoData.meta.counts.findings} advisories <span>·</span>
        Updated ${time(ecoData.meta.collected)}` : "Loading watchlist…"}</div></div>
      <div class="actions"><button class="primary" id="refreshEco">${icon("reset")}Reload</button></div>`;
    $("#refreshEco").onclick = () => loadWatchlist();
    $("#page").innerHTML = ecoData ? ecosystemView() : '<div class="card empty">Loading ecosystem watchlist…</div>';
    if (ecoData) setupEcoFilters();
    return;
  }
  const picker = option("", "Atlas Checkout · Fictional demo", data.demo) +
    data.projects.map(p => option(p, projectLabel(p), !data.demo && p === data.project)).join("");
  const scans = data.scans.slice().reverse().map((s,i) =>
    option(s.scan_id, (i ? "" : "Latest · ") + time(s.observed_at) + (s.incomplete ? " · Incomplete" : ""), s === selected));
  const sameDay = selected && data.scans.filter(s => date(s.observed_at) === date(report.observed_at)).length > 1;
  $("#project").innerHTML = `<div class="identity"><div class="line">
    <h1 class="picker">${esc(projectLabel(data.project))}${icon("down")}<select aria-label="Project" id="projectSelect">${picker}</select></h1>
    ${data.demo ? `<span class="demo">${icon("flask")}Demo data</span>` : ""}</div>
    <div class="meta">${report ? `<span>${icon("box")}${plural(countOf("checked"),"version")} checked</span>
      <span>${Object.keys(report.inputs).map(esc).join(" &amp; ")}</span>
      <button class="${report.incomplete ? "amber" : "green"}" data-tab="Coverage">
      ${report.incomplete ? icon("alert")+"Incomplete coverage" : icon("check")+"Complete coverage"}${icon("next")}</button>` : "No compatible reports"}</div></div>
    <div class="actions">${selected ? `<label class="picker field" title="${time(report.observed_at)}">${icon("calendar")}${sameDay ? time(report.observed_at) : date(report.observed_at)}
      ${icon("down")}<select aria-label="Selected scan" id="scanSelect">${scans.join("")}</select></label>` : ""}
      <button class="primary" id="newScan">${icon("plus")}New scan</button></div>`;
  $("#projectSelect").onchange = e => load(e.target.value ? {project:e.target.value} : {demo:1});
  if (selected) $("#scanSelect").onchange = e => load({...query(), scan:e.target.value}, view);
  $("#newScan").onclick = scanForm;
  $("footer").innerHTML = `<span>${data.demo ? "Fictional demo. " : ""}A version match alone cannot establish installation or compromise.
    ${data.legacy ? `${plural(data.legacy,"older report")} excluded due to missing coverage. Run a new scan for this project.` : ""}</span>
    ${uuid.test(data.project) ? `<details><summary>Project ID</summary><code>${esc(data.project)}</code></details>` : ""}`;
  if (!selected) {
    $("#page").innerHTML = `<div class="card empty">Start a new scan or <button class="text" id="demo">open the fictional demo</button>.</div>`;
    $("#demo").onclick = () => load({demo:1});
    return;
  }
  $("#page").innerHTML = scanNotice() + (view === "Findings" ? overview() : view === "Scan history" ? historyView() : coverage());
  if (view === "Findings") setupFilters();
}

function scanNotice() {
  const warnings = [...Object.values(report.catalogs), ...Object.values(report.feeds)].flatMap(m => m.warnings);
  const gaps = ["skipped", "uncertain", "unchecked"].filter(k => countOf(k)).map(k => `${countOf(k)} ${k}`);
  if (warnings.some(text => /stale/i.test(text))) gaps.push("source data was over 48 hours old");
  else if (warnings.length) gaps.push("some sources were unavailable or limited");
  if (!report.incomplete && !gaps.length && !selected.scope_changed) return "";
  return `<div class="notice">
    ${report.incomplete ? "<strong>Incomplete scan.</strong> Excluded from comparisons. " : ""}
    ${gaps.length ? `Coverage gaps include ${gaps.join(", ")}.` : ""}
    ${selected.scope_changed ? "Input ecosystems changed between scans." : ""}
    ${view !== "Coverage" ? `<button class="text" data-tab="Coverage">Review coverage ${icon("arrow")}</button>` : ""}</div>`;
}

const states = {new:"New", persistent:"Persistent", gone:"No longer observed"};
function comparisonDate() {
  const stamp = findScan(selected.before).observed_at;
  if (date(stamp) === date(report.observed_at)) return time(stamp);
  return date(stamp).slice(-4) === date(report.observed_at).slice(-4) ? shortDate(stamp) : date(stamp);
}

function changes() {
  let content = report.incomplete ? "No comparison for this scan" : "First complete scan";
  if (selected.before) {
    content = `<b>Since ${comparisonDate()}</b><div class="deltas">${Object.entries(states).map(([key,label],i) =>
      `<button data-change="${key}">${icon(["plus","equal","minus"][i])}${selected.changes[key].length} ${label.toLowerCase()}</button>`).join("")}</div>`;
  }
  return `<div class="comparison">${content}<button class="text" data-tab="Scan history">View history ${icon("arrow")}</button></div>`;
}

// Reports already contain canonical package names. Never collapse ecosystems or versions.
const versionKey = f => JSON.stringify([f.ecosystem, f.package, f.version]);
function signal(f) {
  if (f.malicious.length) return "OpenSSF flagged this version as malicious.";
  if (f.driver.kev) return "CISA lists this vulnerability as exploited in the wild.";
  if (f.driver.epss == null) return "No EPSS estimate is available. Check the advisory.";
  return `EPSS estimates a ${percent(f.driver.epss)} chance of exploitation in the wild within 30 days.`;
}

function recommendationReason(first, count) {
  const version = esc(first.version);
  const change = selected.changes?.new.includes(0) ? ` This match is new since ${comparisonDate()}.` : "";
  if (first.malicious.length) return `OpenSSF flagged version ${version} as malicious.${change}`;
  if (first.driver.kev) return `Version ${version} matches a vulnerability CISA lists as exploited in the wild.${change}`;
  const intro = count > 1 ? `Version ${version} has ${count} findings.` : `Version ${version} matches an advisory.`;
  const second = report.findings[1];
  if (first.driver.epss != null && first.priority === second?.priority && first.driver.cvss &&
      first.driver.cvss.score > (second.driver.cvss?.score ?? -1)) {
    return `${intro} Its top match has the highest recorded severity among findings rated ${esc(first.priority)}.`;
  }
  return `${intro} ${signal(first)}`;
}

function topMatches() {
  const key = versionKey(report.findings[0]);
  return report.findings.filter(f => versionKey(f) === key);
}

function recommendation() {
  const first = report.findings[0];
  if (!first) {
    return `<section class="recommendation"><div><h2>${countOf("checked") ? "No matches among checked versions" : "No versions fully checked"}</h2>
      <p>${report.incomplete ? "Review the coverage gaps before drawing conclusions." : "These results reflect the sources available at scan time."}</p>
      <button class="text" data-tab="Coverage">Review coverage ${icon("arrow")}</button></div></section>`;
  }
  return `<section class="recommendation">
    <div><h2>Review ${esc(first.package)} first</h2>
    <p>${recommendationReason(first, topMatches().length)}</p>
    <button class="primary" id="inspect">Inspect evidence ${icon("arrow")}</button></div>
    ${$("#packages").innerHTML}</section>`;
}

const options = () => ({
  Ecosystem:["npm","PyPI"], Priority:data.priorities,
  KEV:["Listed","Not listed","Unknown"], Malicious:["Yes","No"]
});
const sorts = {priority:"Priority", package:"Package", change:"New first"};
function overview() {
  if (!report.findings.length) return recommendation() + changes();
  const repeats = new Set(report.findings.map(versionKey)).size < report.findings.length;
  const priorities = new Map();
  for (const f of report.findings) priorities.set(f.priority, (priorities.get(f.priority) || 0) + 1);
  return `${recommendation()}${changes()}
    <section class="card findings" aria-label="Findings">
    <div class="heading">
      <h2>Findings <span class="number" role="status" id="count"></span></h2>
      <div class="toolbar">
        <label class="field search">${icon("search")}<input type="search" aria-label="Search findings" placeholder="Search packages or IDs" value="${esc(filters.search || "")}"></label>
        <div class="orderControls">
          <button class="field" id="filterToggle" aria-expanded="${!!filters.open}" aria-controls="filterPanel">${icon("filter")}<span>Filters</span>${icon("down")}</button>
          <label class="picker field">${icon("sort")}<span>${sorts[filters.sort] || sorts.priority}</span>${icon("down")}
            <select aria-label="Sort findings" id="sort">
              ${Object.entries(sorts).filter(([k]) => k !== "change" || selected.changes)
                .map(([k,v]) => option(k,v,filters.sort === k)).join("")}</select></label>
        </div>
      </div>
    </div>
    <div id="filterPanel" class="filters" ${filters.open ? "" : "hidden"}>
      ${Object.entries(options()).map(([key,values]) => `<label>${key}
        <select aria-label="${key}">${option("", "All", !filters[key])}
          ${values.map(v => option(v, key === "Priority" ? `${v} (${priorities.get(v) || 0})` : v, filters[key] === v)).join("")}</select>
        </label>`).join("")}
      <button id="reset">${icon("reset")}Reset filters</button>
    </div>
    ${repeats ? `<div class="grouping"><div role="group" aria-label="Group findings">
      <button id="versions">By version</button><button id="individual">All findings</button></div>
      <span id="groupInfo"></span></div>` : ""}
    <div id="rows"></div></section>`;
}

function setupFilters() {
  if (!report.findings.length) return;
  $("footer").insertAdjacentHTML("beforeend", `<button class="text" id="ranking">${icon("help")}How ranking works</button>`);
  $("#ranking").onclick = guide;
  $("#inspect").onclick = () => detail(report, report.findings[0], topMatches());
  $(".search input").oninput = e => { filters.search = e.target.value; drawRows(); };
  $("#filterToggle").onclick = e => {
    filters.open = !filters.open;
    $("#filterPanel").hidden = !filters.open;
    e.currentTarget.setAttribute("aria-expanded", String(filters.open));
  };
  for (const input of document.querySelectorAll("#filterPanel select")) {
    input.onchange = () => {
      filters[input.getAttribute("aria-label")] = input.value;
      drawRows();
    };
  }
  $("#sort").onchange = e => {
    filters.sort = e.target.value;
    $("#sort").parentElement.querySelector("span").textContent = sorts[filters.sort];
    drawRows();
  };
  $("#reset").onclick = () => { filters = {}; render(); $(".search input").focus(); };
  if ($("#versions")) {
    $("#versions").onclick = () => { filters.all = false; drawRows(); };
    $("#individual").onclick = () => { filters.all = true; drawRows(); };
  }
  drawRows();
}

function evidenceText(f) {
  const ids = f.malicious.length ? f.malicious : f.driver.sources;
  const source = f.sources.find(s => ids.includes(s.id) && typeof s.summary === "string" && s.summary.trim());
  return source ? source.summary.trim() : signal(f);
}

function packageMark(ecosystem) {
  const npm = `<path fill="#cb3837" d="M0 7h28v11H14v3H8v-3H0z"/>
    <path fill="#fff" d="M2 9h6v7H6v-5H5v5H2zm7 0h7v7h-4v3H9zm8 0h9v7h-2v-5h-1v5h-2v-5h-1v5h-3z"/><path fill="#cb3837" d="M12 11h1.5v3H12z"/>`;
  const python = `<path fill="#3574a4" d="M14 2Q8 2 8 5v3h6v1H5q-4 0-4 5.5T5 20h2v-3q0-4 4-4h6q3 0 3-3V5q0-3-6-3M11 4a1.2 1.2 0 1 1 0 2.4A1.2 1.2 0 0 1 11 4"/>
    <path transform="rotate(180 14 14)" fill="#f2bc38" d="M14 2Q8 2 8 5v3h6v1H5q-4 0-4 5.5T5 20h2v-3q0-4 4-4h6q3 0 3-3V5q0-3-6-3M11 4a1.2 1.2 0 1 1 0 2.4A1.2 1.2 0 0 1 11 4"/>`;
  return `<svg class="pkgMark" role="img" aria-label="${esc(ecosystem)}" viewBox="0 0 28 28"><title>${esc(ecosystem)}</title>${ecosystem === "npm" ? npm : python}</svg>`;
}

// Apply filters to individual records. Map insertion order retains the strongest matching record.
function matchingGroups() {
  const term = (filters.search || "").trim().toLowerCase();
  const matches = (key,value) => !filters[key] || filters[key] === value;
  const includes = value => value.toLowerCase().includes(term);
  const records = [];
  let idSearch = false;
  for (const f of report.findings) {
    if (!matches("Priority", f.priority) || !matches("Ecosystem", f.ecosystem) ||
        !matches("KEV", kev(f.driver.kev)) || !matches("Malicious", f.malicious.length ? "Yes" : "No")) continue;
    if (term && !includes(`${f.package} ${f.version}`)) {
      if (![f.group, ...f.sources.flatMap(s => [s.id,...s.aliases])].some(includes)) continue;
      idSearch = true;
    }
    records.push(f);
  }
  const map = new Map();
  for (const f of records) {
    const key = filters.all || idSearch ? f : versionKey(f);
    if (!map.has(key)) map.set(key, []);
    map.get(key).push(f);
  }
  return {groups:[...map.values()], count:records.length, idSearch};
}

function drawRows() {
  const {groups, count, idSearch} = matchingGroups();
  const fresh = new Set(selected.changes?.new.map(i => report.findings[i]));
  const hasNew = group => group.some(f => fresh.has(f));
  if (filters.sort === "package") groups.sort(([a],[b]) => a.package.localeCompare(b.package));
  if (filters.sort === "change") groups.sort((a,b) => Number(hasNew(b)) - Number(hasNew(a)));
  const active = Object.keys(options()).filter(k => filters[k]).length;
  $("#filterToggle span").textContent = active ? `Filters (${active})` : "Filters";
  $("#filterToggle").classList.toggle("active", !!active);
  $("#count").textContent = count === report.findings.length ? count : `${count} of ${report.findings.length}`;
  const all = filters.all || idSearch;
  if ($("#versions")) {
    $("#versions").setAttribute("aria-pressed", String(!all));
    $("#individual").setAttribute("aria-pressed", String(!!all));
    $("#versions").disabled = idSearch;
    $("#groupInfo").textContent = idSearch ? "Showing individual ID matches" :
      all ? "One row per finding" : `Grouped into ${plural(groups.length,"version")}`;
  }
  if (!groups.length) {
    $("#rows").innerHTML = `<div class="empty">No findings match your search or filters.
      <button class="text">Reset filters</button></div>`;
    $("#rows button").onclick = $("#reset").onclick;
    return;
  }
  const grouped = groups.some(g => g.length > 1);
  $("#rows").className = `${selected.changes ? "compared" : ""} ${grouped ? "grouped" : ""}`;
  $("#rows").innerHTML = `<div class="columns" aria-hidden="true">
    <span>Dependency</span><span>${grouped ? "Top priority" : "Priority"}</span>
    <span>${grouped ? "Top evidence" : "Evidence"}</span>${grouped ? "<span>Matches</span>" : ""}
    ${selected.changes ? "<span>Change</span>" : ""}</div>` +
    groups.map((group,i) => {
      const f = group[0];
      const status = !hasNew(group) ? "Persistent" : group.every(item => fresh.has(item)) ? "New" : "Mixed";
      const ids = idSearch ? [...new Set([f.group, ...f.sources.flatMap(s => [s.id,...s.aliases])])]
        .filter(id => id.toLowerCase().includes(filters.search.trim().toLowerCase())) : [];
      return `<button class="row" data-finding="${i}" aria-haspopup="dialog">
        <span class="package">${packageMark(f.ecosystem)}<span><b>${esc(f.package)}</b> <code>${esc(f.version)}</code></span></span>
        ${badge(f.priority)}
        <span class="evidence">${ids.length ? `<code>${ids.map(esc).join(", ")}</code> ` : ""}${esc(evidenceText(f))}</span>
        ${grouped ? `<span class="matches">${plural(group.length,"finding")}</span>` : ""}
        ${selected.changes ? `<span class="status ${status === "New" ? "new" : ""}">${status}</span>` : ""}
        ${icon("next")}</button>`;
    }).join("");
  $("#rows").onclick = event => {
    const button = event.target.closest("[data-finding]");
    if (!button) return;
    const group = groups[button.dataset.finding];
    detail(report, group[0], group);
  };
}

function historyView() {
  const rows = data.scans.slice().reverse().map(s => `
    <button class="historyRow ${s === selected ? "active" : ""}" data-scan="${esc(s.scan_id)}">
      <span><b>${time(s.observed_at)}</b><small>${esc(s.project_type)} · ${s.incomplete ? "Incomplete · Excluded" :
        s.before ? "Complete" : "First complete scan"}${s === selected ? " · Selected" : ""}</small></span>
      ${s.incomplete ? '<span class="excluded">Excluded from comparisons</span>' :
        data.priorities.map((p,i) => `<span class="p${i}"><i></i>${s.counts[p]}<small>${p}</small></span>`).join("")}
      ${icon("next")}</button>`).join("");
  return `<section class="card"><div class="heading"><h2>Scan history</h2></div>
    <p class="inset">Select a scan to inspect its report. Only complete scans set a baseline.</p>${rows}</section>
    ${selected.before ? `<section class="card pad"><h2>Changes on ${date(report.observed_at)}</h2>
      <p>Compared with ${time(findScan(selected.before).observed_at)}. A version may disappear when an input or advisory changes. This alone cannot confirm a fix.</p>
      ${selected.scope_changed ? "<p>Input ecosystems changed between scans.</p>" : ""}
      <div class="changeList">${Object.entries(states).map(([key,label]) =>
         `<button class="field" data-change="${key}">${label} · ${selected.changes[key].length}${icon("next")}</button>`).join("")}</div></section>` : ""}`;
}

function coverage() {
  const panels = Object.entries(report.coverage_counts).map(([name,counts]) =>
    `<section class="card pad"><h2>${esc(name)} coverage</h2><p>${esc(report.inputs[name])}</p>
     <div class="counts">${["checked","uncertain","unchecked","skipped"].map(key =>
       `<span><b>${counts[key]}</b> ${key}</span>`).join("")}</div>
     ${counts.versions ? "" : "<p>No supported versions in this input.</p>"}
     ${report.skipped.filter(s => s.ecosystem === name).map(s => `<p class="amber">Skipped ${esc(s.path)} · ${esc(s.reason)}</p>`).join("")}</section>`).join("");
  const sources = [...Object.entries(report.catalogs).map(([name,meta]) => ["OSV "+name,meta]),
    ["CISA KEV",report.feeds.kev],["FIRST EPSS",report.feeds.epss]];
  return `<div class="summaries">${panels}</div>
    <section class="card pad"><h2>Sources at scan time</h2>
      <p>Observed ${time(report.observed_at)} · ${esc(report.coverage)} · ${esc(report.policy)}</p>
      ${sources.map(([label,m]) => `<div class="source"><b>${esc(label)}</b>
        <span>Collected ${time(m.collected)}</span><span>${label.startsWith("OSV") ? "Last checked "+time(m.checked) : "Snapshot "+date(m.date)}</span>
        ${m.warnings.map(w => `<span class="amber">${esc(w)}</span>`).join("")}</div>`).join("")}
    </section>
    <section class="card pad"><h2>Recorded versions</h2><p>Only listed versions are checked. Uncertain means some evidence could not be evaluated. Unchecked means a catalog was unavailable.</p>
    ${report.dependencies.map(d => `<details><summary>${esc(d.ecosystem)} · <b>${esc(d.package)}</b> ${esc(d.version)} · ${esc(d.status)} · ${d.matches} matches</summary>
      <p>${d.paths.map(esc).join(", ")}</p>${d.warnings.map(w => `<p class="amber">${esc(w)}</p>`).join("")}</details>`).join("")}</section>`;
}

function show(title, body, drawer = false) {
  dialog.className = drawer ? "drawer" : "";
  $("#modal").innerHTML = `<div class="modalTitle"><h2 id="dialogTitle">${esc(title)}</h2>
    <button id="close" aria-label="Close">${icon("close")}</button></div>${body}`;
  $("#close").onclick = () => dialog.close();
  if (!dialog.open) dialog.showModal();
  else $("#close").focus({preventScroll:true});
  dialog.scrollTop = 0;
}

function guide() {
  show("How to read ChainPulse", `
    <p>ChainPulse matches versions in your dependency files to public advisories saved on this computer. Versions with several findings are grouped by default. Open a row to inspect each match or use All findings. Searching an advisory ID reveals individual matches.</p>
    ${data?.demo && !isEcosystem() ? `<div class="tip"><b>Try the fictional example</b><p>Open atlas-sync to see why it comes first. Then choose “No longer observed” to see legacy-cart 1.0.0. Coverage shows that the new file records 2.0.0, the reported fix.</p></div>` : ""}
    <h3>How ranking works</h3><p>Malicious package reports come first. Next are vulnerabilities that CISA lists as known exploited (KEV).</p>
    <p>FIRST EPSS estimates the chance a vulnerability will be exploited in the wild over 30 days. High starts at 10%, Medium at 1%, and Low is below 1%. Missing estimates go to Review, ahead of Low. CVSS measures severity and breaks ties within a band, followed by the exact EPSS estimate. These signals describe the vulnerability. They cannot establish whether a project was compromised.</p>
    <p>A match tells you what to investigate. Check the dependency path and advisory before deciding how to respond.</p>
    <h3>Use your own files</h3><p>Choose New scan and reuse the same project name each time. Check Coverage for skipped inputs and the last successful source refreshes. The Project menu switches between your scans and the demo.</p>`);
}

function copyId(value) {
  return `<button class="copy" aria-label="Copy ${esc(value)}" data-copy="${esc(value)}">${icon("copy")}</button>`;
}

function sourceDetail(s) {
  const evidence = s.matches.flatMap(m => {
    const lines = m.listed ? ["Listed version "+esc(m.listed)] : [];
    if (m.events) lines.push(m.events.map(event => Object.entries(event).map(([kind,v]) =>
      esc(kind.replaceAll("_"," "))+" "+esc(v)).join(", ")).join(" → "));
    return lines;
  }).join("<br>");
  const link = data.demo ? esc(s.id) :
    `<a href="https://osv.dev/vulnerability/${encodeURIComponent(s.id)}" target="_blank" rel="noopener noreferrer">${esc(s.id)} ${icon("link")}</a>`;
  return `<section class="sourceDetail"><div class="idLine"><code>${link}</code>${copyId(s.id)}</div>
    <p>${esc(s.summary || "No summary provided")}</p>
    ${s.malicious_report ? `<p>${esc(s.malicious_report.provider)} ${s.malicious_report.origins.map(esc).join(", ")}</p>` : ""}
    <dl><dt>Source published</dt><dd>${time(s.published)}</dd>
    <dt>Source modified</dt><dd>${time(s.modified)}</dd>
    <dt>Version evidence</dt><dd>${evidence}</dd></dl>
    ${s.aliases.length ? `<p>Aliases ${s.aliases.map(id => `<code>${esc(id)}</code>${copyId(id)}`).join(" ")}</p>` : ""}
    ${s.cvss.map(c => `<small>CVSS ${esc(c.version)} · ${esc(c.score)} · ${esc(c.vector)}</small>`).join("")}</section>`;
}

function signals(item) {
  return item.evidence.map(e => `
    <div class="idLine">${e.cve ? `<code>${esc(e.cve)}</code>${copyId(e.cve)}` : "No CVE reported"}
      ${e.cve === item.driver.cve && !item.malicious.length && item.evidence.length > 1 ? " · Determines priority" : ""}</div>
    <dl><dt>CISA KEV</dt><dd>${kev(e.kev)}${e.kev_date ? " · "+date(e.kev_date) : ""}</dd>
      <dt>FIRST EPSS</dt><dd>${percent(e.epss)}${e.score_date ? " · "+date(e.score_date) : ""}</dd>
      <dt>CVSS</dt><dd>${e.cvss ? esc(e.cvss.score)+" (v"+esc(e.cvss.version)+", "+esc(e.cvss.source)+")" : "Unknown"}</dd>
    </dl>`).join("");
}

function detail(row, item, group = [item]) {
  const dep = row.dependencies.find(d => versionKey(d) === versionKey(item));
  const fixes = new Set(item.sources.flatMap(s => s.matches.flatMap(m => (m.events || []).map(e => e.fixed).filter(Boolean))));
  const compared = row === report && selected.changes;
  const change = compared && (compared.new.includes(row.findings.indexOf(item)) ? "New" : "Persistent");
  const step = item.malicious.length ?
    "Trace how this version entered the dependency file. Check build and install logs to see whether it ran." :
    `Trace the recorded path and compare this version with the advisory’s affected range.${fixes.size ? " Check the reported fix against the matching range before updating." : " Check the source for remediation guidance."}`;
  const index = group.indexOf(item);
  show("Finding details", `
    <div class="detailTitle"><h2>${esc(item.package)} <code>${esc(item.version)}</code></h2>${badge(item.priority)}</div>
    <div class="meta"><span>${esc(item.ecosystem)}</span><span>${esc(projectLabel(row.project_id))}</span>
      ${change ? `<span>${change} since ${comparisonDate()}</span>` : ""}
      ${data.demo ? '<span class="demo">Fictional demo</span>' : ""}</div>
    ${group.length > 1 ? `<label class="switchMatch">Finding ${index+1} of ${group.length}
      <select id="match">${group.map((f,i) => option(i, `${i+1}. ${f.priority} · ${evidenceText(f)} · ${f.group}`, i === index)).join("")}</select></label>` : ""}
    <h3>Why this priority</h3>
    <p>${esc(item.reason)}${item.malicious.length ? ". Malicious reports rank first." :
      item.driver.kev ? " Known exploitation takes priority over estimates." : ""}</p>
    <div class="tip"><b>${icon("search")}What to check</b><p>${step}</p></div>
    <h3>Dependency evidence</h3>
    <dl><dt>Observed in scan</dt><dd>${time(row.observed_at)}</dd>
      <dt>Input</dt><dd>${esc(row.inputs[item.ecosystem])}</dd>
      <dt>Recorded paths</dt><dd>${dep ? dep.paths.map(path => `<code>${esc(path)}</code>`).join("<br>") : "Unknown"}</dd>
      <dt>Reported fixes</dt><dd>${fixes.size ? [...fixes].map(esc).join(", ") : "None in the matching evidence"}</dd>
    </dl>
    <h3>Advisory evidence</h3>
    ${item.sources.some(s => s.id === item.group || s.aliases.includes(item.group)) ? "" :
      `<div class="idLine">Group <code>${esc(item.group)}</code>${copyId(item.group)}</div>`}
    ${item.sources.map(sourceDetail).join("")}
    <h3>Priority signals</h3>${signals(item)}
    <small>EPSS estimates exploitation in the wild within 30 days. A version match alone cannot establish installation, execution or compromise.</small>
    <span class="srOnly" id="copyStatus" role="status"></span>`, true);
  if ($("#match")) {
    $("#match").onchange = e => {
      detail(row, group[e.target.value], group);
      $("#match").focus({preventScroll:true});
    };
  }
  for (const button of dialog.querySelectorAll("[data-copy]")) {
    button.onclick = async () => {
      try {
        await navigator.clipboard.writeText(button.dataset.copy);
        button.innerHTML = icon("check");
        $("#copyStatus").textContent = "Copied " + button.dataset.copy;
      } catch {
        button.textContent = "Select the ID to copy";
      }
    };
  }
}

async function changeList(key) {
  let row = report;
  const indexes = selected.changes[key];
  const current = selected;
  if (key === "gone") {
    try {
      row = (await api("/data?"+new URLSearchParams({...query(),scan:selected.before}))).report;
      if (current !== selected || isEcosystem() || dialog.open) return;
    } catch (error) { show("Report unavailable", `<p>${esc(error.message)}</p>`); return; }
  }
  show(states[key], `<p>Compared with ${time(findScan(selected.before).observed_at)}.</p>
    ${key === "gone" ? "<p>These versions matched in the earlier scan. A change in inputs or advisory data can also explain a disappearance.</p>" : ""}
    ${indexes.map(i => {
      const f = row.findings[i];
      return `<button class="changeItem" data-item="${i}"><span>${esc(f.package)}@${esc(f.version)}<small>${esc(f.ecosystem)} · ${esc(f.group)}</small></span>${icon("next")}</button>`;
    }).join("") || "<p>No findings in this group.</p>"}`);
  for (const button of dialog.querySelectorAll("[data-item]")) {
    button.onclick = () => detail(row, row.findings[button.dataset.item]);
  }
}

function scanForm() {
  show("New scan", `<p>Select one or both files. ChainPulse uses local catalogs and saves a report on this computer. It never installs these packages.</p>
    <form><label>Project name<input name="project" required maxlength="128" placeholder="my-app" value="${data.demo ? "" : esc(data.project)}"></label>
    <small>Reuse the name to compare scans of the same project.</small>
    <label>npm · package-lock.json (v3)<input type="file" name="package-lock.json" accept=".json"></label>
    <label>PyPI · requirements.txt (exact pins)<input type="file" name="requirements.txt" accept=".txt"></label>
    <small>UTF-8 files · 16 MiB request limit. Larger files can use the CLI.</small>
    <p class="amber" role="alert"></p><button class="primary">${icon("scan")}Run scan</button></form>`);
  const form = $("form");
  form.onsubmit = async event => {
    event.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    button.textContent = "Scanning…";
    const message = form.querySelector("[role=alert]");
    message.textContent = "";
    try {
      const payload = {project:form.elements.project.value.trim()};
      for (const input of form.querySelectorAll("[type=file]")) {
        const file = input.files[0];
        if (!file) continue;
        if (file.size > 16*1024*1024) throw new Error("File too large. Use the CLI for this scan.");
        payload[input.name] = new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer());
      }
      if (Object.keys(payload).length < 2) throw new Error("Choose at least one file.");
      const saved = await api("/scan", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      dialog.close();
      await load(saved);
    } catch (error) { message.textContent = `${error.message} ${report ? "Still showing the scan from "+time(report.observed_at)+"." : ""}`; }
    finally { button.disabled = false; button.textContent = "Run scan"; }
  };
}

function formatDownloads(n) {
  if (n == null) return "—";
  if (n >= 1e9) return (n / 1e9).toFixed(1) + "B/mo";
  if (n >= 1e6) return (n / 1e6).toFixed(1) + "M/mo";
  if (n >= 1e3) return (n / 1e3).toFixed(1) + "K/mo";
  return n + "/mo";
}

async function loadWatchlist() {
  const id = ++request;
  $("#error").hidden = true;
  try {
    const params = new URLSearchParams(ecoFilters);
    if (data?.demo) params.set("demo", "1");
    const result = await api("/watchlist?" + params);
    if (id !== request) return;
    ecoData = result;
    render();
  } catch (error) {
    if (id !== request) return;
    $("#error").hidden = false;
    $("#error").textContent = error.message;
  }
}

function ecosystemView() {
  const counts = ecoData.meta.counts;
  const notice = `<div class="notice"><strong>Package-level early warning.</strong> Advisories affect widely used MCP &amp; AI-agent packages, not proof that a specific project installs an affected version.</div>`;
  const cards = `<div class="ecoStats">
    <section class="card pad"><strong>${counts.packages}</strong><span>Tracked packages</span></section>
    <section class="card pad"><strong>${counts.by_role.anchor || 0}</strong><span>Core anchors</span></section>
    <section class="card pad"><strong>${counts.by_role.shared_dependency || 0}</strong><span>Shared dependencies</span></section>
    <section class="card pad"><strong>${counts.findings}</strong><span>Advisories matched</span></section>
  </div>`;
  const topDeps = ecoData.packages.slice(0, 8).map(p =>
    `<div class="ecoDep"><div><b>${esc(p.package)}</b> <small>${esc(p.ecosystem)} · ${esc(p.role.replace("_", " "))}</small></div>
      <div class="ecoMeta"><span>${p.dependent_count} anchors</span><span>${formatDownloads(p.monthly_downloads)}</span>
      <span>${p.advisory_count} adv</span></div></div>`).join("");
  const f = ecoFilters;
  const filterBar = `<div class="filters ecoFilters">
    <label class="search">${icon("search")}<input id="ecoQ" placeholder="Search package, CVE, advisory…" value="${esc(f.q)}"></label>
    <label class="picker field">${esc(f.category === "all" ? "All categories" : f.category)}${icon("down")}
      <select id="ecoCat">${[["all","All categories"],["mcp","MCP"],["agent","AI Agent"],["runtime","Runtime"]].map(([k,l]) => option(k,l,f.category===k)).join("")}</select></label>
    <label class="picker field">${esc(f.ecosystem === "all" ? "All ecosystems" : f.ecosystem)}${icon("down")}
      <select id="ecoEco">${[["all","All ecosystems"],["npm","npm"],["PyPI","PyPI"]].map(([k,l]) => option(k,l,f.ecosystem===k)).join("")}</select></label>
    <label class="picker field">${esc(f.priority === "all" ? "All priorities" : f.priority)}${icon("down")}
      <select id="ecoPrio">${option("all","All priorities",f.priority==="all") + ecoData.meta.priorities.map(p => option(p,p,f.priority===p)).join("")}</select></label>
    <label class="picker field">${esc({priority:"Priority",recent:"Newest",popular:"Most shared"}[f.sort])}${icon("down")}
      <select id="ecoSort">${[["priority","Priority"],["recent","Newest"],["popular","Most shared"]].map(([k,l]) => option(k,l,f.sort===k)).join("")}</select></label>
    <input class="field" id="ecoSince" type="date" aria-label="Published since" value="${esc(f.since)}">
  </div>`;
  const rows = ecoData.findings.map((item, i) => `<button class="row" data-eco="${i}">
    <span>${badge(item.priority)}</span>
    <span class="package"><b>${esc(item.package)}</b><small>${esc(item.categories.join(", "))} · used by ${item.dependent_count}</small></span>
    <span class="eco">${esc(item.ecosystem)}</span>
    <span class="advisory">${esc(item.group_id)}<small>${esc(item.published_at ? date(item.published_at) : "Unknown date")}</small></span>
    <span class="status">${esc(item.cves[0] || "No CVE")}</span>
    <span class="epss">${percent(item.epss)}</span>
    ${icon("next")}</button>`).join("");
  return notice + cards +
    `<section class="card"><div class="heading"><h2>Most widely used packages</h2></div><div class="ecoDeps">${topDeps || '<p class="pad">No packages match.</p>'}</div></section>` +
    `<section class="card"><div class="heading"><h2>Package advisories (${ecoData.findings.length})</h2></div>${filterBar}
      <div class="columns"><span>Priority</span><span>Package</span><span>Eco</span><span>Advisory / Published</span><span>CVE</span><span>EPSS</span><span></span></div>
      ${rows || '<div class="empty">No advisories match these filters.</div>'}</section>`;
}

function setupEcoFilters() {
  const bind = (id, key) => {
    const el = $("#" + id);
    if (!el) return;
    el.onchange = () => { ecoFilters[key] = el.value; loadWatchlist(); };
  };
  bind("ecoCat", "category");
  bind("ecoEco", "ecosystem");
  bind("ecoPrio", "priority");
  bind("ecoSort", "sort");
  bind("ecoSince", "since");
  const q = $("#ecoQ");
  if (q) q.onkeydown = e => { if (e.key === "Enter") { ecoFilters.q = q.value; loadWatchlist(); } };
}

function ecoDetail(item) {
  const link = !ecoData.demo && item.source_url
    ? `<a href="${esc(item.source_url)}" target="_blank" rel="noopener noreferrer">${esc(item.group_id)} ${icon("link")}</a>`
    : esc(item.group_id);
  show(item.package + " · " + item.group_id, `
    ${badge(item.priority)} ${ecoData.demo ? '<span class="demo">Fictional example</span>' : ""}
    <h3>Why track this package?</h3>
    <p>${esc(item.reason)}</p>
    <p><b>Role:</b> ${esc(item.role.replace("_", " "))} · <b>Categories:</b> ${esc(item.categories.join(", "))}<br>
    <b>Used by (${item.dependent_count} anchors):</b> ${item.dependents.length ? item.dependents.map(esc).join(", ") : "Anchor package"}<br>
    ${item.monthly_downloads != null ? `<b>Monthly npm downloads:</b> ${esc(formatDownloads(item.monthly_downloads))}<br>` : ""}
    <b>Published:</b> ${date(item.published_at)} · <b>Modified:</b> ${date(item.modified_at)} · <b>Observed:</b> ${time(item.observed_at)}</p>
    <h3>Summary</h3><p>${esc(item.summary || "No summary provided.")}</p>
    <h3>Advisory</h3><p>${link}<br>CVEs: ${item.cves.length ? item.cves.map(esc).join(", ") : "None"}<br>
    KEV: ${kev(item.kev)} · EPSS: ${percent(item.epss)} · CVSS: ${item.cvss_score != null ? esc(item.cvss_score) + " (v" + esc(item.cvss_version) + ")" : "Unknown"}</p>
    ${item.affected_ranges.length ? `<h3>Affected ranges</h3><p>${item.affected_ranges.map(esc).join("<br>")}</p>` : ""}`, true);
}

setupNavigation();
$("#guide").innerHTML = icon("help")+"<span>Guide</span>";
$("#guide").onclick = guide;
document.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button || !data) return;
  const d = button.dataset;
  if (d.tab) {
    ++request;
    $("#error").hidden = true;
    $("#menu").setAttribute("aria-expanded", "false");
    view = d.tab;
    render();
    $("#page").focus({preventScroll:true});
    window.scrollTo(0, 0);
    if (isEcosystem() && !ecoData) loadWatchlist();
  }
  if (d.scan) load({...query(),scan:d.scan});
  if (d.eco) ecoDetail(ecoData.findings[d.eco]);
  if (d.change) changeList(d.change);
});
load();
