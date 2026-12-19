"""
scratch/test_live_server.py
"""
import urllib.request
import urllib.parse
import json

base_url = "http://127.0.0.1:5000"

# 1. Health
with urllib.request.urlopen(f"{base_url}/health") as resp:
    print(f"/health -> {resp.status} {resp.read().decode()}")

# 2. Detect language
req = urllib.request.Request(
    f"{base_url}/api/detect-language",
    data=json.dumps({"code": "#include <stdio.h>\nint main() { printf(\"hi\"); return 0; }"}).encode('utf-8'),
    headers={"Content-Type": "application/json"},
    method="POST"
)
try:
    with urllib.request.urlopen(req) as resp:
        print(f"/api/detect-language -> {resp.status} {resp.read().decode()}")
except Exception as e:
    print(f"/api/detect-language failed: {e}")

# 3. Detect language on review_bp
req2 = urllib.request.Request(
    f"{base_url}/api/review/detect-language",
    data=json.dumps({"code": "def hello():\n    print('world')\n"}).encode('utf-8'),
    headers={"Content-Type": "application/json"},
    method="POST"
)
try:
    with urllib.request.urlopen(req2) as resp:
        print(f"/api/review/detect-language -> {resp.status} {resp.read().decode()}")
except Exception as e:
    print(f"/api/review/detect-language failed: {e}")
