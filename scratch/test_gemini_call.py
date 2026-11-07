import urllib.request
import urllib.error
import json

gemini_key = "AQ.Ab8RN6KRVtrMYjct65GS42CQPtW4hi3VPkQjFp71A0rGs5JDNA"
url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"

payload = {
    "contents": [
        {"parts": [{"text": "وضعیت سیستم هوشمند ارکستراتور IBO-TS را در یک جمله کوتاه تایید کن."}]}
    ],
    "generationConfig": {
        "maxOutputTokens": 100
    }
}

req = urllib.request.Request(
    url,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)

try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        res = json.loads(resp.read().decode())
        print("Gemini API Response SUCCESS:")
        text = res["candidates"][0]["content"]["parts"][0]["text"]
        print(text)
except urllib.error.HTTPError as e:
    print("HTTPError:", e.code, e.read().decode())
except Exception as e:
    print("Error:", e)
