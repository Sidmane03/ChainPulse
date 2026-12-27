"use strict";
const $ = selector => document.querySelector(selector);
const paths = {
  Overview: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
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
const date = stamp => stamp ? new Date(stamp).toLocaleDateString("en-US",
  {month:"short", day:"numeric", year:"numeric", timeZone:"UTC"}) : "Unknown";
const time = stamp => stamp ? date(stamp) + " · " + new Date(stamp).toISOString().slice(11,19) + " UTC" : "Unknown";
const percent = p => p == null ? "Unknown" : Number((100*p).toPrecision(4)) + "%";
const kev = listed => listed == null ? "Unknown" : listed ? "Listed" : "Not listed";
const tabs = ["Overview", "Scan history", "Coverage", "Ecosystem"];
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
    $("#error").textContent = error.message;
    if (!data) $("#page").textContent = "Reload to try again.";
    else render();
  }
}

function render() {
  $("nav").innerHTML = tabs.map(tab => `<button data-tab="${tab}" aria-current="${view === tab ? "page" : "false"}">
    ${icon(tab)}${tab}</button>`).join("");
  const picker = option("", "Atlas Checkout · Demo", data.demo) +
    data.projects.map(p => option(p, p, !data.demo && p === data.project)).join("");
  const scans = data.scans.slice().reverse().map((s,i) =>
    option(s.scan_id, (i ? "" : "Latest · ") + time(s.observed_at) + (s.incomplete ? " · Incomplete" : ""), s === selected));
  $("#project").innerHTML = `<div class="identity"><div class="line">
    <h1 class="picker">${esc(data.project)}${icon("down")}<select aria-label="Project" id="projectSelect">${picker}</select></h1>
    ${data.demo ? '<span class="demo">Demo data</span>' : ""}</div>
    <div class="meta">${report ? `${icon("box")}${report.dependencies.length} package versions
      <span>·</span> ${Object.keys(report.inputs).map(esc).join(" + ")} <span>·</span>
      <button class="${report.incomplete ? "amber" : "green"}" data-tab="Coverage">
      ${report.incomplete ? "Incomplete coverage" : icon("check")+"Complete coverage"}</button>` : "No compatible reports"}</div></div>
    <div class="actions">${selected ? `<label class="picker field">${icon("calendar")}${date(report.observed_at)}
      ${icon("down")}<select aria-label="Selected scan" id="scanSelect">${scans.join("")}</select></label>` : ""}
      <button class="primary" id="newScan">${icon("scan")}New scan</button></div>`;
  $("#projectSelect").onchange = e => load(e.target.value ? {project:e.target.value} : {demo:1});
  if (selected) $("#scanSelect").onchange = e => load({...query(), scan:e.target.value}, view);
  $("#newScan").onclick = scanForm;
  $("footer").innerHTML = (data.demo ? "Limited demo · All packages, advisories, scores and dates are fictional. " : "") +
    "A version match alone cannot establish installation or compromise." +
    (data.legacy ? ` ${data.legacy} older reports lack coverage details and are excluded. Run a new scan to include this project.` : "");
  if (view === tabs[3]) {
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
  if (!selected) {
    $("#page").innerHTML = '<div class="card empty">Start a new scan or select the demo project.</div>';
    return;
  }
  const warning = report.incomplete ? `<div class="notice"><strong>Incomplete scan.</strong> Some inputs or evidence could not be checked. This scan does not replace the last complete baseline.
    <button class="text" data-tab="Coverage">Review coverage ${icon("arrow")}</button></div>` : "";
  $("#page").innerHTML = warning + (view === tabs[0] ? overview() : view === tabs[1] ? historyView() : coverage());
  if (view === tabs[0]) setupFilters();
}

function priorities() {
  const total = report.findings.length;
  let start = 0, arcs = "", labels = "";
  data.priorities.forEach((name,i) => {
    const n = report.findings.filter(f => f.priority === name).length;
    const span = 100 * n / (total || 1);
    const width = span === 100 ? span : span - Math.min(0.85, span/4);
    if (n) arcs += `<circle class="p${i}" cx="60" cy="60" r="51" pathLength="100"
      stroke-dasharray="${width} 100" stroke-dashoffset="${-start}"/>`;
    start += span;
    labels += `<button class="legend p${i}" data-priority="${i}"><i></i>${name}<b>${n}</b></button>`;
  });
  return `<section class="card summary"><h2>Findings by priority</h2>
    <div class="distribution"><div class="ring"><svg viewBox="0 0 120 120" aria-hidden="true">
    ${arcs || '<circle cx="60" cy="60" r="51"/>'}</svg><strong>${total}</strong>Findings</div>
    <div class="legends">${labels}</div></div></section>`;
}

const states = {new:"New", persistent:"Persistent", gone:"No longer observed"};
function changes() {
  const before = findScan(selected.before);
  let body = `<p>${report.incomplete ? "This scan is excluded from comparisons. Open scan history to see complete scans." :
    "This is your first complete scan. Scan this project again to see changes."}</p>`;
  if (before) {
    body = `<div class="metrics">${Object.entries(states).map(([key,label],i) =>
      `<button data-change="${key}"><span><em class="${key}">${icon(["plus","equal","minus"][i])}</em>
        <strong>${selected.changes[key].length}</strong></span>${label}</button>`).join("")}</div>
        <div class="comparison">vs. ${date(before.observed_at)}
        <button class="text" data-tab="Scan history">View history ${icon("arrow")}</button></div>`;
  }
  return `<section class="card summary"><h2>Changes since last complete scan</h2>${body}</section>`;
}

function overview() {
  return `<div class="summaries">${priorities()}${changes()}</div>
    ${selected.scope_changed ? '<div class="notice">Input ecosystems changed. Check coverage before interpreting differences.</div>' : ""}
    <section class="card findings">
    <div class="heading"><h2>Ranked findings <span class="number" id="count"></span></h2>
      <button class="text" id="ranking">${icon("help")}How ranking works</button></div>
    <div class="filters">
      <label class="field search">${icon("search")}<input type="search" aria-label="Search findings" placeholder="Search packages or IDs" value="${esc(filters.search || "")}"></label>
      ${Object.entries({"Ecosystem":["npm","PyPI"], "Priority":data.priorities, "KEV":["Listed","Not listed","Unknown"],
         "Malicious":["Yes","No"]}).map(([key,values]) =>
           `<label class="picker field"><span>${esc(filters[key] ? key+": "+filters[key] : key)}</span>${icon("down")}
           <select aria-label="${key}">${option("", "All · "+key, !filters[key])}
           ${values.map(v => option(v,v,filters[key]===v)).join("")}</select></label>`).join("")}
      <button id="reset">${icon("reset")}Reset</button>
    </div>
    <div id="rows"></div></section>`;
}

function setupFilters() {
  $("#ranking").onclick = guide;
  $(".search input").oninput = e => { filters.search = e.target.value; drawRows(); };
  for (const input of document.querySelectorAll(".filters select")) {
    input.onchange = () => {
      const key = input.getAttribute("aria-label");
      filters[key] = input.value;
      input.parentElement.querySelector("span").textContent = input.value ? key+": "+input.value : key;
      drawRows();
    };
  }
  $("#reset").onclick = () => { filters = {}; render(); $(".search input").focus(); };
  drawRows();
}

function drawRows() {
  const result = [];
  const newFindings = new Set(selected.changes?.new);
  const term = (filters.search || "").trim().toLowerCase();
  const matches = (key,value) => !filters[key] || filters[key] === value;
  report.findings.forEach((f,i) => {
    if (!matches("Priority", f.priority) || !matches("Ecosystem", f.ecosystem) ||
        !matches("KEV", kev(f.driver.kev)) || !matches("Malicious", f.malicious.length ? "Yes" : "No")) return;
    if (term) {
      const ids = f.sources.flatMap(s => [s.id,...s.aliases]);
      if (![f.package, f.version, f.group, ...ids].join(" ").toLowerCase().includes(term)) return;
    }
    const state = selected.changes ? (newFindings.has(i) ? "new" : "persistent") : null;
    result.push(`<button class="row" data-finding="${i}">
      <span>${badge(f.priority)}</span>
      <span class="package"><b>${esc(f.package)}</b> <code>${esc(f.version)}</code></span>
      <span class="eco"><b class="${f.ecosystem === "npm" ? "npm" : "python"}">${f.ecosystem === "npm" ? "npm" : "Py"}</b>${esc(f.ecosystem)}</span>
      <code class="advisory">${esc(f.group)}</code>
      <span class="epss">${percent(f.driver.epss)}</span>
      <span class="status ${state || ""}">${states[state] || (report.incomplete ? "Excluded" : "Baseline")}</span>
      ${icon("next")}</button>`);
  });
  $("#count").textContent = result.length === report.findings.length ? result.length : result.length + " of " + report.findings.length;
  $("#rows").innerHTML = result.length ? `<div class="columns">
    <span>Priority</span><span>Package / Version</span><span>Ecosystem</span><span>Advisory</span><span>EPSS</span><span>Change</span></div>${result.join("")}` :
    `<div class="empty">${report.findings.length ? "No matching findings. Reset the filters to see all findings." :
      report.incomplete ? "No confirmed matches. Coverage is incomplete." : "No matching advisories for the versions checked in this scan."}</div>`;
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
  dialog.scrollTop = 0;
}

function guide() {
  show("How to read ChainPulse", `
    <p>ChainPulse matches versions in your dependency files to public advisories saved on this computer. Each row is one version and one advisory group. Open a row to see why it matched.</p>
    ${data?.demo ? `<div class="tip"><b>Try the fictional example</b><p>Open atlas-sync to see why it comes first. Then choose “No longer observed” to see legacy-cart 1.0.0. Coverage shows that the new file records 2.0.0, the reported fix.</p></div>` : ""}
    <h3>How ranking works</h3><p>Malicious package reports come first. Next are vulnerabilities that CISA lists as known exploited (KEV).</p>
    <p>FIRST EPSS estimates the chance a vulnerability will be exploited in the wild over 30 days. High starts at 10%, Medium at 1%, and Low is below 1%. Missing estimates go to Review. CVSS measures severity and breaks ties within a band.</p>
    <p>A match tells you what to investigate. Check the dependency path and advisory before deciding how to respond.</p>
    <h3>Use your own files</h3><p>Choose New scan and reuse the same project name each time. Check Coverage for skipped inputs and the last successful source refreshes. The Project menu switches between your scans and the demo.</p>`);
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
  return `<article><b>${link}</b><p>${esc(s.summary || "No summary provided")}</p>
    <p><b>Version evidence</b><br>${evidence}</p>
    ${s.malicious_report ? `<p>${esc(s.malicious_report.provider)} ${s.malicious_report.origins.map(esc).join(", ")}</p>` : ""}
    ${s.aliases.length ? "<p>Aliases · "+s.aliases.map(esc).join(", ")+"</p>" : ""}
    ${s.cvss.map(c => `<small>CVSS ${esc(c.version)} · ${esc(c.score)} · ${esc(c.vector)}</small>`).join("")}
    <small>Published ${date(s.published)} · Modified ${date(s.modified)}</small></article>`;
}

function detail(row, item) {
  const dep = row.dependencies.find(d => d.package === item.package && d.version === item.version && d.ecosystem === item.ecosystem);
  const fixes = new Set(item.sources.flatMap(s => s.matches.flatMap(m => (m.events || []).map(e => e.fixed).filter(Boolean))));
  show(item.package + "@" + item.version, `
    ${badge(item.priority)} ${data.demo ? '<span class="demo">Fictional example</span>' : ""}
    <h3>Why investigate this version?</h3><p>${esc(item.reason)}</p>
    <div class="tip"><b>Reported fixed versions</b><p>${fixes.size ? [...fixes].map(esc).join(", ") + " · Check each affected interval below." : "None in the matching evidence."}</p></div>
    <h3>Recorded in ${esc(item.ecosystem)}</h3>
    <p>${esc(row.inputs[item.ecosystem])}<br>${dep.paths.map(esc).join("<br>")}</p>
    <small>Observed ${time(row.observed_at)}</small>
    <h3>Priority signals</h3>
    ${item.evidence.map(e => `<article><b>${esc(e.cve || "No CVE")}</b>
      ${e.cve === item.driver.cve && !item.malicious.length ? " · Drives rank" : ""}
      <p>CISA KEV · ${kev(e.kev)} ${e.kev_date ? date(e.kev_date) : ""}<br>
      FIRST EPSS · ${percent(e.epss)} ${e.score_date ? date(e.score_date) : ""}<br>
      CVSS · ${e.cvss ? esc(e.cvss.score)+" (v"+esc(e.cvss.version)+", "+esc(e.cvss.source)+")" : "Unknown"}</p></article>`).join("")}
    <h3>Advisory evidence (${item.sources.length})</h3>
    ${item.sources.map(sourceDetail).join("")}`, true);
}

async function changeList(key) {
  let row = report;
  const indexes = selected.changes[key];
  const current = selected;
  if (key === "gone") {
    try {
      row = (await api("/data?"+new URLSearchParams({...query(),scan:selected.before}))).report;
      if (current !== selected) return;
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
    } catch (error) { message.textContent = error.message; }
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
  $("#error").hidden = true;
  try {
    const params = new URLSearchParams(ecoFilters);
    if (data?.demo) params.set("demo", "1");
    ecoData = await api("/watchlist?" + params);
    render();
  } catch (error) {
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

$("#guide").innerHTML = icon("help")+"Guide";
$("#guide").onclick = guide;
document.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button || !data) return;
  const d = button.dataset;
  if (d.tab) {
    view = d.tab;
    if (view === tabs[3] && !ecoData) { render(); loadWatchlist(); return; }
    render();
  }
  if (d.scan) load({...query(),scan:d.scan});
  if (d.priority) { filters.Priority = data.priorities[d.priority]; render(); }
  if (d.finding) detail(report, report.findings[d.finding]);
  if (d.eco) ecoDetail(ecoData.findings[d.eco]);
  if (d.change) changeList(d.change);
});
load();
