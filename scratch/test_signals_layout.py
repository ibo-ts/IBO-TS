import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe'
        )
        context = await browser.new_context(
            viewport={'width': 390, 'height': 844},
            user_agent='Mozilla/5.0 (Linux; Android 12; IBO-TS) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 IBO-TS-App/2.3'
        )
        page = await context.new_page()
        await page.goto('http://localhost/?apk=1', wait_until='networkidle')
        
        # Test Option A: Far Left
        await page.evaluate('''() => {
            const ha = document.querySelector('.header-actions');
            // Remove any existing test signals btn
            const old = document.querySelector('.test-signals');
            if (old) old.remove();
            
            const btn = document.createElement('a');
            btn.href = '/signals';
            btn.className = 'test-signals tpl-header-signals';
            btn.innerHTML = '<i class="bi bi-broadcast-pin"></i><span>سیگنال‌ها</span>';
            // append to end of header-actions => in RTL this puts it at far left!
            ha.appendChild(btn);
        }''')
        
        # Add basic styling for test
        await page.add_style_tag(content='''
            .tpl-header-signals {
                display: inline-flex;
                align-items: center;
                gap: 0.4rem;
                padding: 0 0.75rem;
                height: 2.6rem;
                border-radius: 13px;
                border: 1.5px solid rgba(226, 232, 240, .95);
                background: rgba(255, 255, 255, .85);
                backdrop-filter: blur(14px);
                -webkit-backdrop-filter: blur(14px);
                color: #0F172A;
                font-size: 0.82rem;
                font-weight: 700;
                text-decoration: none;
                white-space: nowrap;
                transition: all .2s ease;
                box-shadow: 0 4px 12px -6px rgba(37, 99, 235, .25);
            }
            .tpl-header-signals i {
                color: #2563EB;
                font-size: 1.05rem;
            }
            [data-theme="dark"] .tpl-header-signals {
                background: rgba(21, 29, 48, .82);
                border-color: rgba(255, 255, 255, .12);
                color: #F8FAFC;
            }
            [data-theme="dark"] .tpl-header-signals i {
                color: #38BDF8;
            }
        ''')
        
        await page.screenshot(path='scratch/test_signals_far_left.png')
        
        # Test Option B: Prepend (near center)
        await page.evaluate('''() => {
            const ha = document.querySelector('.header-actions');
            const btn = document.querySelector('.test-signals');
            ha.insertBefore(btn, ha.firstChild);
        }''')
        await page.screenshot(path='scratch/test_signals_near_center.png')
        
        await browser.close()
        print('Screenshots generated for both options!')

asyncio.run(main())

