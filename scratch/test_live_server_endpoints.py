# -*- coding: utf-8 -*-
import json
import urllib.request
import urllib.error

BASE_URL = "http://localhost:3001"

def test_unauthenticated_signals_live():
    req = urllib.request.Request(f"{BASE_URL}/api/v1/signals/live")
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        print("[1] /signals/live without sub:")
        print("    status:", data.get("status"))
        print("    is_subscribed:", data.get("is_subscribed"))
        print("    signals length:", len(data.get("signals", [])))
        print("    message:", data.get("message"))
        assert data.get("status") == "locked", f"Expected locked status, got {data.get('status')}"
        assert data.get("is_subscribed") is False, "Expected is_subscribed=False"
        assert len(data.get("signals", [])) == 0, "Expected 0 live signals for unsubscribed"

def test_unauthenticated_signals_history():
    req = urllib.request.Request(f"{BASE_URL}/api/v1/signals/history?limit=50")
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        signals = data.get("signals", [])
        print(f"[2] /signals/history returned {len(signals)} items for unsubscribed caller")
        for s in signals:
            status = s.get("status")
            assert status != "OPEN", f"Found OPEN signal in unsubscribed history: {s.get('symbol')}"
        print("    All signals in history are closed/non-OPEN!")

if __name__ == "__main__":
    try:
        test_unauthenticated_signals_live()
        test_unauthenticated_signals_history()
        print("\nAll live server signal gating checks PASSED successfully!")
    except Exception as e:
        print("Failed:", e)
        raise

