import asyncio
from playwright.async_api import async_playwright

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',
            headless=True
        )
        context = await browser.new_context(viewport={'width': 1440, 'height': 900})
        page = await context.new_page()

        console_logs = []
        page.on('console', lambda msg: console_logs.append(f'[{msg.type}] {msg.text}'))

        print('Loading page on 8085...')
        await page.goto('http://127.0.0.1:8085/performance', wait_until='domcontentloaded')
        # Wait 8 seconds for async fetches & charts rendering
        await page.wait_for_timeout(8000)

        # Check tables & charts
        status = await page.evaluate('''() => {
            const rows = document.querySelectorAll('#dailyTableBody tr');
            const canvases = document.querySelectorAll('canvas');
            const metrics = document.querySelectorAll('#pnlMetrics > div');
            return {
                daily_table_rows: rows.length,
                first_row_text: rows.length > 0 ? rows[0].innerText : null,
                canvases_count: canvases.length,
                metrics_boxes: metrics.length
            };
        }''')
        print('RENDER_STATUS:', status)

        # Screenshot of the daily performance table area
        table_el = page.locator('#dailyPerformanceTable')
        if await table_el.count() > 0:
            shot_table = r'C:\Users\Administrator\.gemini\antigravity\brain\f9b77825-dd2f-4755-b1af-3aba5a93635b\table_check.png'
            await table_el.screenshot(path=shot_table)
            print('TABLE_SCREENSHOT:', shot_table)

        # Screenshot of charts grid
        charts_el = page.locator('.chart-grid')
        if await charts_el.count() > 0:
            shot_charts = r'C:\Users\Administrator\.gemini\antigravity\brain\f9b77825-dd2f-4755-b1af-3aba5a93635b\charts_check.png'
            await charts_el.screenshot(path=shot_charts)
            print('CHARTS_SCREENSHOT:', shot_charts)

        print('CONSOLE_LOGS:')
        for l in console_logs:
            if 'error' in l.lower() or 'warn' in l.lower() or 'perf' in l.lower():
                print(' ', l)

        await browser.close()

asyncio.run(run())

