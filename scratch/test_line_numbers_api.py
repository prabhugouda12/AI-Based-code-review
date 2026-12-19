import re
import requests

BASE_URL = "http://127.0.0.1:5000"
s = requests.Session()
r = s.get(f"{BASE_URL}/auth/login")
m = re.search(r'name="csrf_token"\s+value="([^"]+)"', r.text)
s.post(
    f"{BASE_URL}/auth/login",
    data={"csrf_token": m.group(1) if m else "", "identity": "eng_tester", "password": "Password123!"},
    allow_redirects=True,
)

# Leading 2 blank lines + Line 3 def + Line 4 ZeroDivisionError
code = "\n\ndef broken_func(x):\n    return x / 0\n"
res = s.post(f"{BASE_URL}/api/review/", json={"code": code, "language": "Python"})
d = res.json()
errs = d.get("result", {}).get("errors_found", [])
print("HTTP:", res.status_code)
print("Line count:", d.get("result", {}).get("line_count"))
print("Errors:", [(e.get("line"), e.get("title") or e.get("problem")) for e in errs])
assert res.status_code == 200
assert any(e.get("line") == 4 for e in errs), f"Expected error at line 4, got {errs}"
print("PASS: Leading blank lines preserved, exact line 4 reported!")
