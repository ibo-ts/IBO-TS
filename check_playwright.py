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
        page_errors = []
        page.on('console', lambda msg: console_logs.append(f'[{msg.type}] {msg.text}'))
        page.on('pageerror', lambda exc: page_errors.append(str(exc)))

        print('Navigating with domcontentloaded to http://127.0.0.1:8085/performance ...')
        await page.goto('http://127.0.0.1:8085/performance', wait_until='domcontentloaded', timeout=15000)
        await page.wait_for_timeout(4000)

        # Inspect layout and rendering
        data = await page.evaluate('''() => {
            const h = document.querySelector('.site-header');
            const d = document.querySelector('.tpl-dock');
            const charts = document.querySelectorAll('canvas');
            const tableRows = document.querySelectorAll('#dailyTableBody tr');
            const metrics = document.querySelector('#pnlMetrics');
            return {
                title: document.title,
                header_exists: !!h,
                header_height: h ? h.offsetHeight : 0,
                dock_exists: !!d,
                charts_count: charts.length,
                daily_table_rows: tableRows.length,
                metrics_exists: !!metrics,
                pnl_metrics_html: metrics ? metrics.children.length : 0
            };
        }''')
        print('PAGE_DATA:', data)

        shot_path = r'C:\Users\Administrator\.gemini\antigravity\brain\f9b77825-dd2f-4755-b1af-3aba5a93635b\local_performance_audit.png'
        await page.screenshot(path=shot_path, full_page=True)
        print('FULL_PAGE_SCREENSHOT:', shot_path)

        header_shot_path = r'C:\Users\Administrator\.gemini\antigravity\brain\f9b77825-dd2f-4755-b1af-3aba5a93635b\header_check.png'
        header_el = page.locator('.site-header')
        if await header_el.count() > 0:
            await header_el.screenshot(path=header_shot_path)
            print('HEADER_SCREENSHOT:', header_shot_path)

        print('PAGE_ERRORS:', page_errors)
        print('CONSOLE_LOGS_SAMPLE:', console_logs[-10:])

        await browser.close()

asyncio.run(run())
