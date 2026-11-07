import urllib.request
import urllib.error
import json

gemini_key = "AQ.Ab8RN6KRVtrMYjct65GS42CQPtW4hi3VPkQjFp71A0rGs5JDNA"
test_models = ["gemini-3.8-flash-lite", "gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-flash-latest", "gemini-3.8-flash"]

for m in test_models:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={gemini_key}"
    payload = {
        "contents": [{"parts": [{"text": "Hello"}]}],
        "generationConfig": {"maxOutputTokens": 20}
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            res = json.loads(resp.read().decode())
            txt = res["candidates"][0]["content"]["parts"][0]["text"].strip()
            print(f"Model {m} SUCCESS: {txt}")
            break
    except urllib.error.HTTPError as e:
        print(f"Model {m} failed: {e.code}")
    except Exception as e:
        print(f"Model {m} error: {e}")

