import urllib.request
import json

gemini_key = "AQ.Ab8RN6KRVtrMYjct65GS42CQPtW4hi3VPkQjFp71A0rGs5JDNA"
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={gemini_key}"

req = urllib.request.Request(url)
with urllib.request.urlopen(req, timeout=10) as resp:
    data = json.loads(resp.read().decode())
    models = [m["name"].replace("models/", "") for m in data.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
    print(f"Available generateContent models ({len(models)}):")
    for m in models:
        print(" -", m)

