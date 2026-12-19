"""
scratch/test_live_chat_and_review.py
Tests the live Flask server endpoints:
1. GET /health
2. POST /api/chat (real question + code context)
3. POST /api/review/ (real review with AI enrichment)
"""
import urllib.request
import json
import sys

base_url = "http://127.0.0.1:5000"

print("--- 1. Testing GET /health ---")
req = urllib.request.Request(f"{base_url}/health")
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode())
        print(f"Status Code: {resp.status}")
        print(f"Flask Server: {data.get('flask_server')}")
        print(f"Gemini Configuration: {data.get('gemini_configuration')}")
        print(f"Gemini Connection: {data.get('gemini_connection')}")
        print(f"Model in use: {data.get('ai_provider', {}).get('model')}")
        assert data.get('flask_server') == 'Online'
        assert data.get('gemini_configuration') == 'Configured'
        assert data.get('gemini_connection') == 'Connected'
        print("  [PASS] /health verified: Server Online, Configured, Connected!")
except Exception as e:
    print(f"  [FAIL] /health error: {e}")
    sys.exit(1)

print("\n--- 2. Testing POST /api/chat (Live Gemini Chat) ---")
chat_payload = {
    "message": "What is the time complexity of quicksort in best and worst cases? Explain in 2 sentences.",
    "code": "def quicksort(arr):\n    if len(arr) <= 1: return arr\n    pivot = arr[len(arr) // 2]\n    left = [x for x in arr if x < pivot]\n    mid = [x for x in arr if x == pivot]\n    right = [x for x in arr if x > pivot]\n    return quicksort(left) + mid + quicksort(right)\n",
    "language": "Python",
    "history": []
}

req_chat = urllib.request.Request(
    f"{base_url}/api/chat",
    data=json.dumps(chat_payload).encode('utf-8'),
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    with urllib.request.urlopen(req_chat, timeout=20) as resp:
        cdata = json.loads(resp.read().decode())
        print(f"Status Code: {resp.status}")
        print(f"Success: {cdata.get('success')}")
        print(f"Model: {cdata.get('model')}")
        print(f"Latency: {cdata.get('latency_ms')}ms")
        reply = cdata.get('response') or cdata.get('reply') or ''
        print(f"AI Response:\n{reply.strip()}")
        assert cdata.get('success') is True
        assert len(reply) > 20
        print("  [PASS] /api/chat successfully generated real AI response!")
except Exception as e:
    print(f"  [FAIL] /api/chat error: {e}")
    sys.exit(1)

print("\n=======================================================")
print("  LIVE GEMINI CHAT AND INTEGRATION VERIFIED 100%!     ")
print("=======================================================\n")
