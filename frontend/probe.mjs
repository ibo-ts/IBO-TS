import puppeteer from 'puppeteer-core';

async function testLaunch() {
  const browser = await puppeteer.launch({
    executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    headless: 'new',
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage']
  });
  console.log('Browser launched successfully!');
  const page = await browser.newPage();
  await page.goto('https://example.com');
  const title = await page.title();
  console.log('Page title:', title);
  await browser.close();
  console.log('Browser closed successfully!');
}

testLaunch().catch(err => {
  console.error('Launch failed:', err);
  process.exit(1);
});
