import httpx
import re

def inspect_portal():
    with httpx.Client(timeout=15.0, follow_redirects=True) as client:
        r = client.get("https://developer.myket.ir/")
        print("Final URL:", r.url)
        print("Status:", r.status_code)
        
        # Look for script URLs
        scripts = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', r.text)
        print("Scripts:", scripts[:5])
        
        # Check login or auth keywords
        keywords = re.findall(r'(\b[\w\/\-\.]*(?:auth|login|signin|token|account|user)[\w\/\-\.]*\b)', r.text, re.IGNORECASE)
        print("Auth keywords in index:", set(keywords[:10]))

if __name__ == "__main__":
    inspect_portal()
