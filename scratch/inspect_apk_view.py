import subprocess
import os

out_path = os.path.abspath('scratch/apk_screenshot.png')
chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
cmd = [
    chrome_path,
    '--headless=new',
    '--disable-gpu',
    '--virtual-time-budget=5000',
    '--window-size=390,844',
    '--user-agent=Mozilla/5.0 (Linux; Android 12; IBO-TS) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 IBO-TS-App/2.3',
    f'--screenshot={out_path}',
    'http://localhost/?apk=1'
]
res = subprocess.run(cmd, capture_output=True, text=True)
print('Return code:', res.returncode)
print('Screenshot exists:', os.path.exists(out_path))
if os.path.exists(out_path):
    print('Size:', os.path.getsize(out_path))
