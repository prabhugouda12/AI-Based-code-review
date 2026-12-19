import requests
import json
import time
import re

BASE_URL = "http://127.0.0.1:5000"

def trace_execution():
    session = requests.Session()
    # Login
    get_res = session.get(f"{BASE_URL}/auth/login")
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', get_res.text)
    csrf_token = m.group(1) if m else ""
    login_res = session.post(
        f"{BASE_URL}/auth/login",
        data={"identity": "alice@example.com", "password": "password123", "csrf_token": csrf_token},
        allow_redirects=True
    )
    print("Logged in, status:", login_res.status_code)

    code = """print("TERMINAL TEST STARTED")
for i in range(1, 11):
    print("OUTPUT LINE", i)
print("TERMINAL TEST COMPLETED")
"""

    print("\n--- STAGE 3: Flask Execution Route (POST /api/terminal/start) ---")
    t0 = time.time()
    res = session.post(f"{BASE_URL}/api/terminal/start", json={"code": code, "language": "Python"})
    t1 = time.time()
    print("HTTP Status:", res.status_code, "in", round((t1 - t0)*1000), "ms")
    start_data = res.json()
    print("Response JSON:", json.dumps(start_data, indent=2))

    exec_id = start_data.get("execution_id")

    print("\n--- STAGE 8 & 9: Backend Output Delivery & Frontend Polling ---")
    offset = 0
    poll_count = 0
    while poll_count < 10:
        poll_count += 1
        out_res = session.get(f"{BASE_URL}/api/terminal/output?execution_id={exec_id}&offset={offset}&wait=0.5")
        out_data = out_res.json()
        print(f"\nPoll #{poll_count} (offset={offset}): HTTP {out_res.status_code}")
        print(f"  success: {out_data.get('success')}")
        print(f"  is_running: {out_data.get('is_running')}")
        print(f"  exit_code: {out_data.get('exit_code')}")
        print(f"  next_offset: {out_data.get('next_offset')}")
        print(f"  output chunk: {repr(out_data.get('output'))}")
        offset = out_data.get("next_offset", offset)
        if not out_data.get("is_running"):
            print("Process marked finished by backend.")
            break
        time.sleep(0.1)

if __name__ == "__main__":
    trace_execution()
