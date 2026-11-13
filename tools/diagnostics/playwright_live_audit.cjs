/* Read-only Playwright audit for the deployed IBO-TS public surface.
 *
 * Usage (with a temporary Playwright install):
 *   PLAYWRIGHT_MODULE=<path-to-node_modules/playwright> node tools/diagnostics/playwright_live_audit.cjs <out-dir>
 */
const fs = require("fs");
const path = require("path");

const modulePath = process.env.PLAYWRIGHT_MODULE;
if (!modulePath) throw new Error("PLAYWRIGHT_MODULE must point to Playwright's installed package directory");
const { chromium } = require(modulePath);
const outDir = path.resolve(process.argv[2] || "test-artifacts/playwright-live");
fs.mkdirSync(outDir, { recursive: true });

const targets = [
  { name: "home-desktop", url: "https://ibo-ts.com/", viewport: { width: 1440, height: 900 } },
  { name: "performance-desktop", url: "https://ibo-ts.com/performance", viewport: { width: 1440, height: 900 } },
  { name: "home-mobile", url: "https://ibo-ts.com/", viewport: { width: 412, height: 915 }, isMobile: true, hasTouch: true },
  { name: "performance-mobile", url: "https://ibo-ts.com/performance", viewport: { width: 412, height: 915 }, isMobile: true, hasTouch: true },
];

async function auditTarget(browser, target) {
  const context = await browser.newContext({
    viewport: target.viewport,
    isMobile: Boolean(target.isMobile),
    hasTouch: Boolean(target.hasTouch),
    deviceScaleFactor: 1,
  });
  const page = await context.newPage();
  const consoleErrors = [];
  const pageErrors = [];
  const failedRequests = [];
  page.on("console", (message) => {
    if (message.type() === "error") consoleErrors.push(message.text());
  });
  page.on("pageerror", (error) => pageErrors.push(String(error)));
  page.on("requestfailed", (request) => failedRequests.push({ url: request.url(), error: request.failure()?.errorText || "unknown" }));

  const response = await page.goto(target.url, { waitUntil: "domcontentloaded", timeout: 45000 });
  await page.waitForTimeout(3500);
  const browserFacts = await page.evaluate(() => ({
    title: document.title,
    documentWidth: document.documentElement.scrollWidth,
    viewportWidth: window.innerWidth,
    canvasCount: document.querySelectorAll("canvas").length,
    chartCanvasCount: document.querySelectorAll("canvas[id^='chart']").length,
    visibleDialogs: [...document.querySelectorAll("[role='dialog'], .modal-overlay.active")].filter((node) => {
      const style = getComputedStyle(node);
      return style.display !== "none" && style.visibility !== "hidden";
    }).length,
  }));
  await page.screenshot({ path: path.join(outDir, `${target.name}.png`), fullPage: true });
  await context.close();
  return {
    target: target.name,
    url: target.url,
    status: response ? response.status() : null,
    noHorizontalOverflow: browserFacts.documentWidth <= browserFacts.viewportWidth,
    ...browserFacts,
    consoleErrors,
    pageErrors,
    failedRequests,
  };
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const apiContext = await browser.newContext();
    const apiResponse = await apiContext.request.get("https://ibo-ts.com/api/v1/signals/performance", { timeout: 30000 });
    const apiPayload = await apiResponse.json();
    await apiContext.close();
    const report = {
      generatedAt: new Date().toISOString(),
      performanceApi: {
        status: apiResponse.status(),
        dataSource: apiPayload.data_source || null,
        timeframe: apiPayload.timeframe || null,
        equityCurvePoints: Array.isArray(apiPayload.equity_curve) ? apiPayload.equity_curve.length : null,
      },
      pages: [],
    };
    for (const target of targets) report.pages.push(await auditTarget(browser, target));
    fs.writeFileSync(path.join(outDir, "report.json"), JSON.stringify(report, null, 2));
    console.log(JSON.stringify(report, null, 2));
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error.stack || String(error));
  process.exitCode = 1;
});
