import urllib.request
import json

api_key = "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"
url = "https://openrouter.ai/api/v1/chat/completions"

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
    "HTTP-Referer": "https://ibo-ts.com",
    "X-Title": "IBO-TS Orchestrator"
}

payload = {
    "model": "nvidia/nemotron-3.5-lightning:free",
    "messages": [
        {"role": "user", "content": "سلام، یک پیام کوتاه تایید برای سیستم بفرست."}
    ]
}

req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers)
with urllib.request.urlopen(req) as resp:
    res = json.loads(resp.read().decode())
    print("Full response:", json.dumps(res, indent=2, ensure_ascii=False))
