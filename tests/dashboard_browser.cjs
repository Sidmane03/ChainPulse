"use strict";
const {chromium} = require("playwright-core");
const assert = require("node:assert/strict");
const url = process.argv[2];

async function check(page) {
  const q = selector => page.locator(selector);
  const rows = q("#rows .row");
  const search = q(".search input");
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("request", req => {
    if (!req.url().startsWith(url)) errors.push(`Unexpected request ${req.url()}`);
  });
  const fits = async width => {
    await page.setViewportSize({width, height:844});
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth &&
      [...document.querySelectorAll(".findings, dialog[open]")].every(el => el.scrollWidth <= el.clientWidth)),
      `Overflow at ${width}px`);
  };
  const openTab = async tab => {
    if (await q("#menu").isVisible()) await q("#menu").click();
    await q(`nav [data-tab="${tab}"]`).click();
  };
  const escape = () => page.keyboard.press("Escape");
  await page.goto(url);
  await q("#inspect").waitFor();
  assert.equal(await rows.count(), 8);
  assert.match(await q(".recommendation").innerText(), /atlas-sync.*OpenSSF/s);
  for (const width of [1440,1024,768,390,320]) await fits(width);
  await fits(390);
  await q("#menu").click();
  await escape();
  assert.equal(await q("nav").isVisible(), false);
  await q("#inspect").press("Enter");
  assert.equal((await q("dialog").boundingBox()).width, 390);
  assert.match(await q("dialog").innerText(), /MAL-0000-1/);
  assert.match(await q("dialog").innerText(), /FIRST EPSS\s+Unknown/);
  await escape();
  assert.ok(await q("#inspect").evaluate(el => el === document.activeElement));
  await rows.last().focus();
  const y = await page.evaluate(() => window.scrollY);
  await page.keyboard.press("Enter");
  await escape();
  assert.equal(await page.evaluate(() => window.scrollY), y);
  assert.ok(await rows.last().evaluate(el => el === document.activeElement));

  await q("#filterToggle").click();
  for (const [key, value] of Object.entries({Ecosystem:"npm",Priority:"Known exploited",KEV:"Listed",Malicious:"No"})) {
    await q(`#filterPanel [aria-label="${key}"]`).selectOption(value);
  }
  assert.equal(await rows.count(), 1);
  await rows.first().click();
  assert.match(await q("dialog").innerText(), /3\.1\.5/);
  assert.match(await q("dialog").innerText(), /DEMO-ROUTER/);
  await escape();
  await search.fill("missing");
  assert.equal(await rows.count(), 0);
  assert.match(await q(".recommendation").innerText(), /atlas-sync/);
  await q("#rows .empty button").click();
  await q("#sort").selectOption("change");
  assert.match(await rows.nth(1).innerText(), /orbit-auth/);
  await q("[data-change=gone]").click();
  await q(".changeItem").click();
  assert.match(await q("dialog").innerText(), /legacy-cart 1\.0\.0/);
  assert.match(await q("dialog").innerText(), /Dec 10/);
  await escape();

  await openTab("Scan history");
  assert.equal(await q(".historyRow").count(), 3);
  await q(".historyRow").nth(1).click();
  await q(".notice").waitFor();
  assert.match(await q(".notice").innerText(), /1 skipped/);
  assert.equal(await q("[data-change]").count(), 0);
  await q(".notice button").click();
  assert.match(await q("#page").innerText(), /Skipped/);
  await openTab("Findings");
  await q("#scanSelect").selectOption({index:2});
  await q(".comparison").filter({hasText:"First complete scan"}).waitFor();
  assert.equal(await rows.count(), 7);
  await search.fill("relay-router");
  await openTab("Ecosystem");
  await q("#ecoCat").selectOption("agent");
  await q("#ecoCat option[value=agent][selected]").waitFor({state:"attached"});
  await fits(390);
  await openTab("Findings");
  assert.equal(await search.inputValue(), "relay-router");
  await openTab("Ecosystem");
  assert.equal(await q("#ecoCat").inputValue(), "agent");
  await openTab("Findings");

  // Real uploads go only to the temporary server created by dashboard_browser.py.
  const scan = async pins => {
    await q("#newScan").click();
    await q("form [name=project]").fill("Offline test");
    await q('form [accept=".txt"]').setInputFiles({
      name:"requirements.txt", mimeType:"text/plain", buffer:Buffer.from(pins)
    });
    await q("form button").click();
    await q("dialog").waitFor({state:"hidden"});
  };
  await scan("demo_lib==1.0");
  await q(".recommendation").filter({hasText:"demo-lib"}).waitFor();
  assert.equal(await q("#projectSelect").inputValue(), "Offline test");
  await fits(390);
  await scan("demo_lib==2.0");
  await q(".recommendation").filter({hasText:"No matches among checked versions"}).waitFor();
  assert.match(await q("[data-change=gone]").innerText(), /1 no longer/);
  await fits(390);
  await q("#projectSelect").selectOption("");
  await q(".demo").waitFor();

  // Exercise grouped, mixed and stale cases without modifying the saved fixture.
  await page.route("**/data?*", async route => {
    const data = await (await route.fetch()).json();
    const report = data.report;
    const extra = structuredClone(report.findings.at(-1));
    const first = report.findings[0];
    Object.assign(extra, {package:first.package,version:first.version,ecosystem:first.ecosystem});
    extra.driver.epss = extra.evidence[0].epss = 0;
    extra.sources[0].aliases.push("ALIAS-123");
    extra.sources[0].summary = "<em>Plain text</em>";
    data.scans.at(-1).changes.persistent.push(report.findings.length);
    report.findings.push(extra);
    report.findings[1].package = "long-name-".repeat(15);
    await route.fulfill({json:data});
  }, {times:1});
  await page.reload();
  await q("#versions").waitFor();
  for (const w of [320,390,761,1024,1440]) await fits(w);
  assert.equal(await rows.count(), 8);
  assert.match(await rows.first().innerText(), /Mixed/);
  await rows.first().click();
  await q("#match").selectOption("1");
  assert.match(await q("dialog").innerText(), /FIRST EPSS\s+0%/);
  assert.equal(await q("dialog em").count(), 0);
  await escape();
  await q("#individual").click();
  assert.equal(await rows.count(), 9);
  await q("#versions").click();
  await search.fill("alias-123");
  assert.equal(await rows.count(), 1);
  assert.match(await rows.first().innerText(), /ALIAS-123/);
  await search.fill("atlas-sync");
  await q("#filterToggle").click();
  await q("#filterPanel [aria-label=Priority]").selectOption("Low");
  assert.match(await rows.first().innerText(), /Low/);
  assert.match(await q(".recommendation").innerText(), /OpenSSF/);

  await page.route("**/data?*", async route => {
    const data = await (await route.fetch()).json();
    data.report.feeds.kev.warnings.push("Stale snapshot. Run kev-refresh");
    data.report.incomplete = true;
    data.scans[data.scans.length - 1] = {scan_id:data.report.scan_id, incomplete:true, observed_at:data.report.observed_at};
    await route.fulfill({json:data});
  }, {times:1});
  await page.reload();
  await q(".notice").waitFor();
  assert.match(await q(".notice").innerText(), /48 hours/);
  assert.equal(await q("[data-change]").count(), 0);
  assert.deepEqual(errors, []);
}

(async () => {
  const browser = await chromium.launch({channel:process.env.BROWSER_CHANNEL || "chrome",headless:true});
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(7000);
    await check(page);
    console.log("Dashboard browser checks passed");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
