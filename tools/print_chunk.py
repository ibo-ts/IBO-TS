import httpx

url = "https://developer.myket.ir/fa/chunk-ZLXRV6YC.js"

def print_chunk():
    with httpx.Client(timeout=30.0) as client:
        r = client.get(url)
        print(r.text[:4000])
        print("..." * 10)
        print(r.text[4000:8000])

if __name__ == "__main__":
    print_chunk()

