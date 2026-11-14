import json

transcript_path = r"C:\Users\Administrator\.gemini\antigravity\brain\99b15232-04f1-4d27-bda9-0bba325090ca\.system_generated\logs\transcript.jsonl"
with open(transcript_path, "r", encoding="utf-8") as f:
    for i, line in enumerate(f):
        if 910 <= i <= 925:
            d = json.loads(line)
            src = d.get('source')
            typ = d.get('type')
            cnt = str(d.get('content'))[:140].replace('\n', ' ')
            print(f"Line {i} | src={src} | typ={typ} | {cnt}")
