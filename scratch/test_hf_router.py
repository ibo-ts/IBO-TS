import urllib.request
import urllib.error
import json

hf_key = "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"
# Hugging Face OpenAI-compatible endpoint
url = "https://router.huggingface.co/hf-inference/v1/chat/completions"

headers = {
    "Authorization": f"Bearer {hf_key}",
    "Content-Type": "application/json"
}

payload = {
    "model": "Qwen/Qwen2.5-Coder-32B-Instruct",
    "messages": [{"role": "user", "content": "سلام، لطفا یک جمله کوتاه بگو."}],
    "max_tokens": 50
}

req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers)
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        res = json.loads(resp.read().decode())
        print("HF Router SUCCESS:", res["choices"][0]["message"]["content"])
except urllib.error.HTTPError as e:
    print("HF Router HTTPError:", e.code, e.read().decode())
except Exception as e:
    print("HF Router Error:", e)
