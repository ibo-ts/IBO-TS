import urllib.request
import urllib.error
import json

hf_key = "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"
# HuggingFace standard chat / text-generation endpoint
model = "meta-llama/Llama-3.2-3B-Instruct"
url = f"https://api-inference.huggingface.co/models/{model}"

headers = {
    "Authorization": f"Bearer {hf_key}",
    "Content-Type": "application/json"
}

payload = {
    "inputs": "User: سلام وضعیت را بگو.\nAssistant: ",
    "parameters": {"max_new_tokens": 50}
}

req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers)
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        res = json.loads(resp.read().decode())
        print("HuggingFace Response SUCCESS:")
        print(res)
except urllib.error.HTTPError as e:
    print("HF HTTPError:", e.code, e.read().decode())
except Exception as e:
    print("HF Error:", e)

