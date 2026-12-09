const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const { audit, injectFailureProbe } = require("./dashboard_browser_smoke.cjs");
let browser;

before(async () => {
  browser = await chromium.launch({
    executablePath: process.env.PLAYWRIGHT_BROWSER_EXECUTABLE ||
      (process.platform === "win32" ? "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" : undefined),
    headless: true
  });
});
after(async () => { if (browser) await browser.close(); });

async function verifyFault(mutate, expected) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
  try {
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(process.env.DASHBOARD_URL, { waitUntil: "load" });
    await page.waitForSelector("#arrivalsChart .point");
    await page.evaluate(() => document.fonts.ready);
    await mutate(page);
    if (expected) await assert.rejects(audit(page, "failure guard", errors), expected);
    else await audit(page, "healthy candidate", errors);
  } finally {
    await context.close();
  }
}

test("healthy candidate passes", () => verifyFault(async () => {}, null));
test("overlapping graph labels are rejected", () => verifyFault(
  page => injectFailureProbe(page, "overlap"), /overlapping graph point labels/));
test("overlapping headings and controls are rejected", () => verifyFault(page => page.evaluate(() => {
  Object.assign(document.getElementById("freshnessPill").style, { position: "fixed", left: "24px", top: "24px" });
}), /overlapping headings or controls/));
test("overflowing text is rejected", () => verifyFault(page => page.evaluate(() => {
  const value = document.querySelector(".card .value");
  Object.assign(value.style, { width: "1px", whiteSpace: "nowrap", overflow: "hidden" });
}), /text overflow/));
test("missing arrival graph is rejected", () => verifyFault(page => page.evaluate(() => {
  document.querySelectorAll("#arrivalsChart .point").forEach(point => point.remove());
}), /missing arrival graph/));
test("missing growth graph is rejected", () => verifyFault(page => page.evaluate(() => {
  document.querySelectorAll("#growthChart .point").forEach(point => point.remove());
}), /missing growth graph/));
test("unresponsive filter is rejected", () => verifyFault(async page => {
  await page.locator("#segmentMode").evaluate(select => {
    select.addEventListener("change", event => event.stopImmediatePropagation(), true);
  });
  await page.selectOption("#segmentMode", "country");
}, /filter state mismatch/));
test("JavaScript errors are rejected", () => verifyFault(async page => {
  const observed = page.waitForEvent("pageerror");
  await page.evaluate(() => { setTimeout(() => { throw new Error("Intentional UI guard probe"); }, 0); });
  await observed;
}, /JavaScript errors/));
