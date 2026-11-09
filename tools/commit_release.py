import httpx
import json

TOKEN = "96072780-2275-4eb4-b6bc-c9c4c0db1167"
PKG = "com.ibots.trading"

headers = {
    "X-Access-Token": TOKEN,
    "Accept": "application/json",
    "Content-Type": "application/json",
    "User-Agent": "IBO-TS/1.0"
}

def update_bundle_notes():
    url = f"https://developer.myket.ir/api/partners/applications/{PKG}/release-bundle"
    payload = {
        "title": "2.3.9",
        "stagedRolloutPercent": 100,
        "translationInfos": [
            {
                "language": "Fa",
                "description": "۱. اصلاح عنوان فارسی برنامه و آغاز با واژه فارسی (ربات معامله‌گر و تحلیل‌گر هوشمند IBO-TS).\n۲. رفع مشکل عدم اتصال پرداخت AIDL در اندروید ۱۲ و ۱۴ با اصلاح دسترسی‌های Queries در منیفست و قوانین Proguard.\n۳. حذف کامل تب و بخش سیگنال از محیط اپلیکیشن اندروید مطابق با قوانین مایکت."
            },
            {
                "language": "En",
                "description": "1. Persian title compliance update.\n2. In-App Billing AIDL queries and proguard fixes for Android 12 and 14.\n3. Complete removal of signal section from app environment in compliance with store regulations."
            }
        ]
    }
    r = httpx.put(url, headers=headers, json=payload, timeout=20.0)
    print("PUT release-bundle Status:", r.status_code)
    print("Response:", r.text)
    return r.status_code in (200, 204)

def commit_bundle():
    url = f"https://developer.myket.ir/api/partners/applications/{PKG}/release-bundle/commit"
    payload = {
        "isManualPublish": False
    }
    r = httpx.post(url, headers=headers, json=payload, timeout=25.0)
    print("\nPOST release-bundle/commit Status:", r.status_code)
    print("Response:", r.text)
    return r.status_code in (200, 201, 204)

if __name__ == "__main__":
    print("Step 1: Updating release notes...")
    update_bundle_notes()
    print("\nStep 2: Committing release bundle to Myket for review...")
    commit_bundle()

