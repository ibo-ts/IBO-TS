import asyncio
from playwright.async_api import async_playwright
from PIL import Image
import shutil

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
        await page.goto('http://localhost/?apk=1', wait_until='load', timeout=15000)
        await asyncio.sleep(1)
        await page.screenshot(path='scratch/final_apk_rendered.png')
        await browser.close()
        
    im = Image.open('scratch/final_apk_rendered.png')
    crop = im.crop((0, 0, im.size[0], 120))
    crop.save('scratch/final_header_crop.png')
    shutil.copy('scratch/final_header_crop.png', r'C:\Users\Administrator\.gemini\antigravity\brain\f9b77825-dd2f-4755-b1af-3aba5a93635b\final_header_crop.png')
    print('Rendered and cropped successfully!')

asyncio.run(main())
