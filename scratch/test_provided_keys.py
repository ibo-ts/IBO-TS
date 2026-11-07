import urllib.request
import json

openrouter_keys = [
    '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',
    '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',
    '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'
]

print("--- Testing OpenRouter Keys ---")
for idx, k in enumerate(openrouter_keys):
    req = urllib.request.Request(
        'https://openrouter.ai/api/v1/auth/key',
        headers={'Authorization': f'Bearer {k}'}
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            label = data.get('data', {}).get('label')
            limit = data.get('data', {}).get('limit')
            usage = data.get('data', {}).get('usage')
            print(f"OpenRouter Key {idx+1} VALID! label={label}, limit={limit}, usage={usage}")
    except Exception as e:
        print(f"OpenRouter Key {idx+1} Error: {e}")

hf_keys = [
    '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',
    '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'
]
print("\n--- Testing HuggingFace Keys ---")
for idx, k in enumerate(hf_keys):
    req = urllib.request.Request(
        'https://huggingface.co/api/whoami-v2',
        headers={'Authorization': f'Bearer {k}'}
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            print(f"HuggingFace Key {idx+1} VALID! user={data.get('name')}")
    except Exception as e:
        print(f"HuggingFace Key {idx+1} Error: {e}")

gemini_keys = [
    'AQ.Ab8RN6KRVtrMYjct65GS42CQPtW4hi3VPkQjFp71A0rGs5JDNA',
    'AQ.Ab8RN6L1k-kfIybJxPtk5t-ra6CYBBiJZjHOtCFOw1bZBeq6Jw',
    'AQ.Ab8RN6KftzaJ9m7cXjIZipCnKifJghfpfrbvA0FsaMJL8Fr78g',
    'AQ.Ab8RN6KT4pwXxHkN81ZWclEo_x_sLIdmWQV0aLbk5iBlClHlSg'
]
print("\n--- Testing AQ Keys ---")
for idx, k in enumerate(gemini_keys):
    # Test with Google AI Studio / Gemini API endpoint
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={k}"
    req = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            count = len(data.get('models', []))
            print(f"Google Gemini Key {idx+1} VALID! models_available={count}")
    except Exception as e:
        print(f"Key {idx+1} (AQ...) Google API response: {e}")

