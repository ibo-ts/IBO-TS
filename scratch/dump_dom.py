import subprocess
import json

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
cmd = [
    chrome_path,
    '--headless=new',
    '--disable-gpu',
    '--window-size=390,844',
    '--user-agent=Mozilla/5.0 (Linux; Android 12; IBO-TS) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 IBO-TS-App/2.3',
    '--dump-dom',
    'http://localhost/?apk=1'
]
res = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
with open('scratch/dom_dump.html', 'w', encoding='utf-8') as f:
    f.write(res.stdout)

print('DOM dumped, length:', len(res.stdout))

