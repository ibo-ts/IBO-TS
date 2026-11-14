/* Read-only Playwright audit for the deployed IBO-TS public surface.
 *
 * Usage (with a temporary Playwright install):
 *   PLAYWRIGHT_MODULE=<path-to-node_modules/playwright> node tools/diagnostics/playwright_live_audit.cjs <out-dir>
 */
const fs = require("fs");
const path = require("path");

const modulePath = process.env.PLAYWRIGHT_MODULE;
if (!modulePath) throw new Error("PLAYWRIGHT_MODULE must point to Playwright's installed package directory");
const { chromium, firefox } = require(modulePath);
const browserEngine = process.env.PLAYWRIGHT_BROWSER === "firefox" ? firefox : chromium;
const outDir = path.resolve(process.argv[2] || "test-artifacts/playwright-live");
fs.mkdirSync(outDir, { recursive: true });

const targets = [
  { name: "home-desktop", url: "https://ibo-ts.com/", viewport: { width: 1440, height: 900 } },
  { name: "performance-desktop", url: "https://ibo-ts.com/performance", viewport: { width: 1440, height: 900 } },
  { name: "home-mobile", url: "https://ibo-ts.com/", viewport: { width: 412, height: 915 }, isMobile: true, hasTouch: true },
  { name: "performance-mobile", url: "https://ibo-ts.com/performance", viewport: { width: 412, height: 915 }, isMobile: true, hasTouch: true },
];

async function auditTarget(browser, target) {
  const contextOptions = {
    viewport: target.viewport,
    deviceScaleFactor: 1,
  };
  // Firefox lacks Playwright's mobile emulation flags, but viewport checks
  // remain valid for responsive/overflow coverage.
  if (process.env.PLAYWRIGHT_BROWSER !== "firefox") {
    contextOptions.isMobile = Boolean(target.isMobile);
    contextOptions.hasTouch = Boolean(target.hasTouch);
  }
  const context = await browser.newContext(contextOptions);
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
  const browserFacts = await page.evaluate(() => {
    const visibleDialogs = [...document.querySelectorAll("[role='dialog'], .modal-overlay.active")]
      .filter((node) => {
        const style = getComputedStyle(node);
        return style.display !== "none" && style.visibility !== "hidden";
      })
      .map((node) => {
        const rect = node.getBoundingClientRect();
        return {
          id: node.id || null,
          className: typeof node.className === "string" ? node.className : null,
          role: node.getAttribute("role"),
          ariaHidden: node.getAttribute("aria-hidden"),
          width: Math.round(rect.width),
          height: Math.round(rect.height),
        };
      });
    return {
    title: document.title,
    documentWidth: document.documentElement.scrollWidth,
    viewportWidth: window.innerWidth,
    canvasCount: document.querySelectorAll("canvas").length,
    chartCanvasCount: document.querySelectorAll("canvas[id^='chart']").length,
    visibleDialogs,
    };
  });
  let timeframeInteraction = null;
  if (target.name.startsWith("performance-")) {
    timeframeInteraction = [];
    for (const timeframe of ["1h", "24h", "7d", "30d", "all"]) {
      const responsePromise = page.waitForResponse(
        (candidate) => candidate.url().includes("/api/v1/signals/performance?")
          && new URL(candidate.url()).searchParams.get("timeframe") === timeframe,
        { timeout: 20000 },
      );
      await page.locator(`.tf-btn[data-tf='${timeframe}']`).click();
      const apiResponse = await responsePromise;
      await page.waitForTimeout(250);
      timeframeInteraction.push({
        timeframe,
        status: apiResponse.status(),
        active: await page.locator(`.tf-btn[data-tf='${timeframe}']`).evaluate((node) => node.classList.contains("active")),
      });
    }
  }
  await page.screenshot({ path: path.join(outDir, `${target.name}.png`), fullPage: true });
  await context.close();
  return {
    target: target.name,
    url: target.url,
    status: response ? response.status() : null,
    noHorizontalOverflow: browserFacts.documentWidth <= browserFacts.viewportWidth,
    ...browserFacts,
    timeframeInteraction,
    consoleErrors,
    pageErrors,
    failedRequests,
  };
}

(async () => {
  const browser = await browserEngine.launch({
    headless: true,
    ...(process.env.PLAYWRIGHT_EXECUTABLE ? { executablePath: process.env.PLAYWRIGHT_EXECUTABLE } : {}),
  });
  try {
    const apiContext = await browser.newContext();
    const apiResponse = await apiContext.request.get("https://ibo-ts.com/api/v1/signals/performance", { timeout: 30000 });
    const apiPayload = await apiResponse.json();
    await apiContext.close();
    const report = {
      generatedAt: new Date().toISOString(),
      browserEngine: process.env.PLAYWRIGHT_BROWSER || "chromium",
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
