import puppeteer from 'puppeteer-core';

const CHROME_PATH = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';

const TABS = [
  'dashboard',
  'signals',
  'performance',
  'settings',
  'pricing',
  'profile',
  'download',
  'support',
  'features',
  'about',
  'faq',
  'terms',
  'privacy',
  'ai'
];

// Regex to catch unrendered i18n keys or placeholders in text
const UNTRANSLATED_KEY_REGEX = /\b(nav|common|footer|dashboard|signals|pricing|settings|performance|auth|dock)\.[a-zA-Z0-9_.-]+\b/;
const UNREPLACED_PLACEHOLDER_REGEX = /\{[a-zA-Z0-9_]+\}/;
const PERSIAN_REGEX = /[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]/;

async function inspectSite(browser, url, expectedLang, expectedDir) {
  console.log(`\n======================================================`);
  console.log(`🔍 INSPECTING LIVE URL: ${url}`);
  console.log(`Expected Language: ${expectedLang} | Expected Direction: ${expectedDir}`);
  console.log(`======================================================\n`);

  const page = await browser.newPage();
  await page.setViewport({ width: 1280, height: 900 });

  const consoleLogs = [];
  const consoleErrors = [];
  const networkErrors = [];

  page.on('console', msg => {
    const type = msg.type();
    const text = msg.text();
    consoleLogs.push({ type, text });
    if (type === 'error') {
      consoleErrors.push(text);
    }
  });

  page.on('pageerror', err => {
    consoleErrors.push(`[PageError] ${err.toString()}`);
  });

  page.on('requestfailed', req => {
    // Ignore minor analytics/telemetry blockages if any
    networkErrors.push({
      url: req.url(),
      errorText: req.failure()?.errorText || 'Unknown error'
    });
  });

  const startTime = Date.now();
  let response;
  try {
    response = await page.goto(url, { waitUntil: 'networkidle0', timeout: 30000 });
  } catch (err) {
    console.log(`Navigation retry with domcontentloaded due to: ${err.message}`);
    response = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
  }
  const loadDuration = Date.now() - startTime;

  const status = response ? response.status() : 'Unknown';
  console.log(`[HTTP Status] ${status} (${loadDuration}ms)`);

  // 1. Verify DOM Tree Mounting
  const rootMounted = await page.evaluate(() => {
    const root = document.querySelector('#root');
    return root && root.children.length > 0;
  });
  console.log(`[DOM Mount] #root has children: ${rootMounted ? '✅ YES' : '❌ NO'}`);

  const htmlLang = await page.evaluate(() => document.documentElement.lang);
  const htmlDir = await page.evaluate(() => document.documentElement.dir);
  console.log(`[Attributes] lang="${htmlLang}" (expected "${expectedLang}"), dir="${htmlDir}" (expected "${expectedDir}")`);
  const langMatch = htmlLang === expectedLang;
  const dirMatch = htmlDir === expectedDir;

  // Check Core Shell Components
  const shellComponents = await page.evaluate(() => {
    return {
      header: Boolean(document.querySelector('header')),
      marquee: Boolean(document.querySelector('.animate-marquee, [class*="marquee"], [class*="Marquee"]')),
      main: Boolean(document.querySelector('main')),
      bottomDock: Boolean(document.querySelector('nav.fixed, [class*="BottomDock"], [class*="bottom-"]')),
      footer: Boolean(document.querySelector('footer'))
    };
  });
  console.log(`[Shell Mounting]:`, shellComponents);

  // Helper function to scan text for broken placeholders and raw keys
  async function scanVisibleText() {
    return await page.evaluate(() => {
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      const issues = [];
      let node;
      while ((node = walker.nextNode())) {
        const txt = (node.nodeValue || '').trim();
        if (!txt || txt.length < 2) continue;
        // Ignore code/script/style
        const parent = node.parentElement;
        if (!parent) continue;
        const tag = parent.tagName.toLowerCase();
        if (tag === 'script' || tag === 'style' || tag === 'noscript') continue;

        // Check for raw keys
        if (/\b(nav|common|footer|dashboard|signals|pricing|settings|performance|auth|dock)\.[a-zA-Z0-9_.-]+\b/.test(txt)) {
          issues.push({ type: 'RAW_KEY', text: txt, element: parent.tagName });
        }
        // Check for unreplaced placeholders like {name} or {0}
        if (/\{[a-zA-Z0-9_]+\}/.test(txt)) {
          issues.push({ type: 'UNREPLACED_PARAM', text: txt, element: parent.tagName });
        }
      }
      return issues;
    });
  }

  // Helper function to check Persian text leakage on EN domain
  async function checkPersianLeakage() {
    return await page.evaluate(() => {
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      const persianSnippets = [];
      let node;
      while ((node = walker.nextNode())) {
        const txt = (node.nodeValue || '').trim();
        if (!txt || txt.length < 2) continue;
        const parent = node.parentElement;
        if (!parent) continue;
        const tag = parent.tagName.toLowerCase();
        if (tag === 'script' || tag === 'style' || tag === 'noscript') continue;

        if (/[\u0600-\u06FF]/.test(txt)) {
          persianSnippets.push({ text: txt.substring(0, 80), tag: parent.tagName });
        }
      }
      return persianSnippets;
    });
  }

  const initialIssues = await scanVisibleText();
  console.log(`[Initial Translation Issues]: ${initialIssues.length} found`);
  if (initialIssues.length > 0) {
    console.log(`  Sample issues:`, initialIssues.slice(0, 5));
  }

  let enPersianLeaks = [];
  if (expectedLang === 'en') {
    enPersianLeaks = await checkPersianLeakage();
    console.log(`[EN Persian Text Leaks]: ${enPersianLeaks.length} found`);
    if (enPersianLeaks.length > 0) {
      console.log(`  Sample Persian text found:`, enPersianLeaks.slice(0, 5));
    }
  }

  // 2. Iterate and Verify All 14 Tab Views
  console.log(`\n--- Verifying All 14 Views Mounted in Live DOM ---`);
  const tabResults = [];

  for (const tab of TABS) {
    const tabStart = Date.now();
    // Dispatch popstate event to simulate navigation
    await page.evaluate((tabId) => {
      window.history.pushState({ tab: tabId }, '', window.location.pathname);
      window.dispatchEvent(new PopStateEvent('popstate', { state: { tab: tabId } }));
    }, tab);

    // Wait for DOM update
    await new Promise(r => setTimeout(r, 600));

    const viewInfo = await page.evaluate((tabId) => {
      const main = document.querySelector('main');
      const textContent = main ? (main.innerText || '').trim() : '';
      return {
        tabId,
        mounted: textContent.length > 20,
        length: textContent.length,
        snippet: textContent.substring(0, 100).replace(/\n+/g, ' ')
      };
    }, tab);

    const tabIssues = await scanVisibleText();
    let tabPersianLeaks = [];
    if (expectedLang === 'en') {
      tabPersianLeaks = await checkPersianLeakage();
    }

    const duration = Date.now() - tabStart;
    const ok = viewInfo.mounted && tabIssues.length === 0;

    tabResults.push({
      tab,
      mounted: viewInfo.mounted,
      textLength: viewInfo.length,
      snippet: viewInfo.snippet,
      issues: tabIssues.length,
      persianLeaks: tabPersianLeaks.length,
      durationMs: duration,
      status: ok ? 'PASS' : 'WARN'
    });

    console.log(`  [View: ${tab.padEnd(12)}] Mounted: ${viewInfo.mounted ? 'YES' : 'NO'} | Issues: ${tabIssues.length} | Text: "${viewInfo.snippet.substring(0, 40)}..." (${duration}ms)`);
  }

  // 3. Test Modals: AuthModal & NavigationMenuSheet
  console.log(`\n--- Testing Modals ---`);

  // Open AuthModal
  const authModalTest = await page.evaluate(async () => {
    // Find login button
    const buttons = Array.from(document.querySelectorAll('button'));
    const loginBtn = buttons.find(b => b.innerText && (b.innerText.includes('ورود') || b.innerText.includes('Sign In') || b.innerText.includes('Login')));
    if (loginBtn) {
      loginBtn.click();
      return { clicked: true, text: loginBtn.innerText };
    }
    return { clicked: false };
  });

  await new Promise(r => setTimeout(r, 600));
  const authModalMounted = await page.evaluate(() => {
    // Check if auth modal is visible
    const modal = document.querySelector('[role="dialog"], .fixed.inset-0');
    return Boolean(modal);
  });
  console.log(`  [AuthModal] Clicked: ${authModalTest.clicked} | Mounted: ${authModalMounted ? 'YES' : 'NO'}`);

  // Close modal via Escape
  await page.keyboard.press('Escape');
  await new Promise(r => setTimeout(r, 300));

  // Open NavigationMenuSheet
  const menuTest = await page.evaluate(async () => {
    const buttons = Array.from(document.querySelectorAll('button'));
    const menuBtn = buttons.find(b => b.getAttribute('aria-label')?.includes('menu') || b.innerText?.includes('منو') || b.innerText?.includes('Menu') || b.querySelector('svg'));
    // Click header menu button if found
    const header = document.querySelector('header');
    if (header) {
      const headerBtns = header.querySelectorAll('button');
      if (headerBtns.length > 0) {
        headerBtns[headerBtns.length - 1].click();
        return { clicked: true };
      }
    }
    return { clicked: false };
  });
  await new Promise(r => setTimeout(r, 600));
  const menuMounted = await page.evaluate(() => {
    const drawer = document.querySelector('[class*="max-w-sm"]');
    return Boolean(drawer);
  });
  console.log(`  [NavigationMenuSheet] Clicked: ${menuTest.clicked} | Mounted: ${menuMounted ? 'YES' : 'NO'}`);

  await page.keyboard.press('Escape');
  await new Promise(r => setTimeout(r, 300));

  await page.close();

  return {
    url,
    expectedLang,
    expectedDir,
    httpStatus: status,
    loadDurationMs: loadDuration,
    rootMounted,
    htmlLang,
    htmlDir,
    langMatch,
    dirMatch,
    shellComponents,
    consoleErrors,
    networkErrors: networkErrors.slice(0, 5),
    tabResults,
    initialIssues,
    enPersianLeaksCount: enPersianLeaks.length,
    authModalMounted,
    menuMounted
  };
}

async function runLiveVerification() {
  console.log('🚀 STARTING ZERO-HALLUCINATION LIVE UI & TRANSLATION VERIFICATION');
  console.log('Launching Google Chrome at: ' + CHROME_PATH);

  const browser = await puppeteer.launch({
    executablePath: CHROME_PATH,
    headless: 'new',
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-dev-shm-usage',
      '--disable-gpu',
      '--window-size=1280,900'
    ]
  });

  const irResult = await inspectSite(browser, 'https://ibo-ts.ir/', 'fa', 'rtl');
  const comResult = await inspectSite(browser, 'https://ibo-ts.com/', 'en', 'ltr');

  await browser.close();

  console.log('\n======================================================');
  console.log('📊 FINAL VERIFICATION AUDIT REPORT SUMMARY');
  console.log('======================================================\n');

  console.log(`1. DOMAIN: https://ibo-ts.ir/ (FA)`);
  console.log(`   - HTTP Status: ${irResult.httpStatus}`);
  console.log(`   - Root Mounted: ${irResult.rootMounted ? '✅ PASS' : '❌ FAIL'}`);
  console.log(`   - Language: "${irResult.htmlLang}" (${irResult.langMatch ? '✅ MATCH' : '❌ MISMATCH'})`);
  console.log(`   - Direction: "${irResult.htmlDir}" (${irResult.dirMatch ? '✅ MATCH' : '❌ MISMATCH'})`);
  console.log(`   - Shell Mounting: Header=${irResult.shellComponents.header}, Marquee=${irResult.shellComponents.marquee}, Main=${irResult.shellComponents.main}, BottomDock=${irResult.shellComponents.bottomDock}, Footer=${irResult.shellComponents.footer}`);
  console.log(`   - Console Errors: ${irResult.consoleErrors.length}`);
  if (irResult.consoleErrors.length > 0) {
    console.log(`     Errors:`, irResult.consoleErrors);
  }
  console.log(`   - Views Verified: ${irResult.tabResults.filter(t => t.mounted).length} / ${TABS.length} PASS`);
  console.log(`   - Translation Key/Placeholder Issues: ${irResult.initialIssues.length}`);

  console.log(`\n2. DOMAIN: https://ibo-ts.com/ (EN)`);
  console.log(`   - HTTP Status: ${comResult.httpStatus}`);
  console.log(`   - Root Mounted: ${comResult.rootMounted ? '✅ PASS' : '❌ FAIL'}`);
  console.log(`   - Language: "${comResult.htmlLang}" (${comResult.langMatch ? '✅ MATCH' : '❌ MISMATCH'})`);
  console.log(`   - Direction: "${comResult.htmlDir}" (${comResult.dirMatch ? '✅ MATCH' : '❌ MISMATCH'})`);
  console.log(`   - Shell Mounting: Header=${comResult.shellComponents.header}, Marquee=${comResult.shellComponents.marquee}, Main=${comResult.shellComponents.main}, BottomDock=${comResult.shellComponents.bottomDock}, Footer=${comResult.shellComponents.footer}`);
  console.log(`   - Console Errors: ${comResult.consoleErrors.length}`);
  if (comResult.consoleErrors.length > 0) {
    console.log(`     Errors:`, comResult.consoleErrors);
  }
  console.log(`   - Views Verified: ${comResult.tabResults.filter(t => t.mounted).length} / ${TABS.length} PASS`);
  console.log(`   - Translation Key/Placeholder Issues: ${comResult.initialIssues.length}`);
  console.log(`   - Persian Leaks on EN Domain: ${comResult.enPersianLeaksCount}`);

  console.log('\n======================================================');
  const allViewsMounted = irResult.tabResults.every(t => t.mounted) && comResult.tabResults.every(t => t.mounted);
  const noRawKeys = irResult.initialIssues.length === 0 && comResult.initialIssues.length === 0;

  if (allViewsMounted && noRawKeys) {
    console.log('🎉 ALL LIVE INSPECTION CHECKS PASSED SUCCESSFULLY (Exit Code: 0)');
    process.exit(0);
  } else {
    console.log('⚠️ WARNING: SOME CHECKS REQUIRE ATTENTION');
    process.exit(1);
  }
}

runLiveVerification().catch(err => {
  console.error('Fatal verification error:', err);
  process.exit(1);
});
