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
        
        info = await page.evaluate('''() => {
            const getBox = sel => {
                const el = document.querySelector(sel);
                if (!el) return null;
                const r = el.getBoundingClientRect();
                const s = window.getComputedStyle(el);
                return {
                    rect: { x: Math.round(r.x), y: Math.round(r.y), width: Math.round(r.width), height: Math.round(r.height) },
                    display: s.display,
                    visibility: s.visibility,
                    opacity: s.opacity,
                    direction: s.direction
                };
            };
            return {
                html_dir: document.documentElement.dir,
                body_dir: document.body.dir,
                header: getBox('.site-header'),
                header_container: getBox('.header-container'),
                brand: getBox('.brand-wrapper'),
                brand_img: getBox('.brand-logo-img'),
                brand_text: getBox('.brand-text-block'),
                main_nav: getBox('.tpl-main-nav'),
                header_actions: getBox('.header-actions'),
                burger: getBox('.tpl-burger'),
                theme_toggle: getBox('.tpl-theme-toggle'),
                auth_container: getBox('#tplAuthContainer')
            };
        }''')
        
        import json
        print(json.dumps(info, indent=2))
        
        await page.screenshot(path='scratch/pw_mobile.png')
        await browser.close()

asyncio.run(main())
