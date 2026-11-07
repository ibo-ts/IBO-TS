import urllib.request, json

url = "https://api.brevo.com/v3/smtp/email"
payload = {
    "sender": {"name": "IBO-TS Official", "email": "auth@ibo-ts.com"},
    "to": [{"email": "ali.khani0916@gmail.com"}],
    "subject": "تست ارسال ایمیل رسمی IBO-TS",
    "htmlContent": "<p dir='rtl'>این یک ایمیل تستی جهت بررسی وضعیت ارسال از طریق سرویس رسمی IBO-TS است.</p>",
    "textContent": "این یک ایمیل تستی است."
}
key = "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"

req = urllib.request.Request(
    url,
    data=json.dumps(payload).encode('utf-8'),
    headers={
        "api-key": key,
        "Content-Type": "application/json",
        "accept": "application/json"
    }
)

try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        print("Response status:", resp.status)
        print("Response body:", resp.read().decode())
except urllib.error.HTTPError as e:
    print("HTTPError code:", e.code)
    print("HTTPError body:", e.read().decode())
except Exception as e:
    print("General exception:", e)

