import urllib.request
import urllib.error
import json

api_key = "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"

# 1. Fetch available free models
url_models = "https://openrouter.ai/api/v1/models"
req = urllib.request.Request(url_models, headers={"Authorization": f"Bearer {api_key}"})
try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode())
        free_models = [m["id"] for m in data.get("data", []) if ":free" in m["id"] or m.get("pricing", {}).get("prompt") == "0"]
        print(f"Found {len(free_models)} free models on OpenRouter:")
        for fm in free_models[:10]:
            print(" -", fm)
except Exception as e:
    print("Error fetching models:", e)

