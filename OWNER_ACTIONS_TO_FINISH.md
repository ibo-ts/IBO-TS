# Owner actions to finish production verification

These steps require the owner's production secrets or server access. Do not paste secrets into Git or chat.

## 1. Production Android signing

Set these environment variables in the build runner's secret store:

```text
KEYSTORE_PATH=<absolute path to the existing production keystore>
KEYSTORE_PASSWORD=<secret>
KEY_ALIAS=ibots
KEY_PASSWORD=<secret>
```

Then run from the repository root:

```powershell
./android/gradlew.bat -p android assembleRelease --no-daemon
```

Verify the artifact before any upload:

```powershell
Get-Item android/app/build/outputs/apk/release/app-release.apk
& $env:ANDROID_SDK_ROOT/build-tools/34.0.0/apksigner.bat verify --verbose android/app/build/outputs/apk/release/app-release.apk
Get-FileHash android/app/build/outputs/apk/release/app-release.apk -Algorithm SHA256
```

The existing temporary-key APK is only a local draft and must not be uploaded.

## 2. Nginx/security-header reload

Deploy both files together:

```text
nginx/nginx.conf
nginx/security_headers.conf
```

The container/native config must expose `security_headers.conf` at `/etc/nginx/security_headers.conf`. Validate and reload using the process manager that owns Nginx, then verify externally:

```bash
nginx -t
systemctl reload nginx
curl -sSI https://ibo-ts.com/
curl -sSI https://ibo-ts.com/performance
```

Expected headers include HSTS, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, and Permissions-Policy.

## 3. Scanner health

Restart only the owned scanner service, then verify its health endpoint and logs. Do not kill an unknown PID. Record the HTTP status and timestamp in `ONLINE_AUDIT_REPORT.md`.

## 4. Managed-auth staging

Set `SUPABASE_AUTH_ENABLED=true` only in the deployment secret environment after supplying the real project URL/JWKS access. Test an already-linked identity and an email-collision negative case in staging before production enablement.

## 5. Store upload

Upload only the APK signed by the production keystore through an authenticated Myket/Google Play portal or official API. Record the provider response code and release identifier; local files are never proof of an external upload.
