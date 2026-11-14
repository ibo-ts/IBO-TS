import subprocess
import time

chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
user_data = r"C:\Users\Administrator\AppData\Local\Temp\chrome_perf_profile"

proc = subprocess.Popen([
    chrome_path,
    "--headless=new",
    "--remote-debugging-port=9223",
    f"--user-data-dir={user_data}",
    "--disable-gpu",
    "--no-sandbox",
    "--ignore-certificate-errors",
    "http://127.0.0.1/performance"
])

try:
    time.sleep(4)
    result = subprocess.run(["node", "tools/diagnose_perf.js"], capture_output=True, text=True, timeout=20)
    print("STDOUT:\n", result.stdout)
    print("STDERR:\n", result.stderr)
finally:
    proc.terminate()

