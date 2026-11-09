import httpx, hashlib, json

email = 'ali.electromobile@gmail.com'
password = 'Ali0916/Ali0916/'
secret = hashlib.sha1(password.encode('utf-8')).hexdigest()

client = httpx.Client(timeout=15.0)
client.post('https://developer.myket.ir/api/dev-auth/sign-in', json={
    'identifier': email, 'pw': password, 'secret': secret, 'verificationCode': '', 'retry': False
})

r = client.get('https://developer.myket.ir/api/applications/com.ibots.trading')
data = r.json()
print("Keys in app data:", list(data.keys()))
for t in data.get('translationInfos', []):
    print("Lang:", t.get('language'), "| Title:", t.get('title'))

