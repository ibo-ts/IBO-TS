import urllib.request
import json

gemini_key = "AQ.Ab8RN6KRVtrMYjct65GS42CQPtW4hi3VPkQjFp71A0rGs5JDNA"
url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent?key={gemini_key}"
payload = {"contents": [{"parts": [{"text": "Hello"}]}]}
req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req) as resp:
    print(resp.read().decode())

