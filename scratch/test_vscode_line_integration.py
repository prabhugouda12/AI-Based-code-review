import re
import time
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

# 1. Test large 500-line Python file with exact error line numbers (including blank lines)
lines = ["# Large file header", ""]
lines.extend(f"val_{i} = {i}" for i in range(3, 250))
lines.append("def bug_at_250(arr):")          # line 250
lines.append("    for idx in range(len(arr) + 1):")  # line 251 (off-by-one)
lines.append("        print(arr[idx])")       # line 252
lines.extend(f"val_{i} = {i}" for i in range(253, 499))
lines.append("res_500 = 10 / 0")               # line 499 (ZeroDivisionError)
large_code = "\n".join(lines) + "\n"

r1 = s.post(f"{BASE_URL}/api/review/", json={"code": large_code, "language": "Python"})
assert r1.status_code == 200, r1.text
d1 = r1.json()["result"]
err_lines = sorted(set(e.get("line") for e in d1.get("errors_found", []) if e.get("line")))
print("Test 1 (500-line exact lines):", err_lines, "line_count:", d1.get("line_count"))
assert 251 in err_lines and 499 in err_lines, f"Expected lines 251 and 499 in {err_lines}"

# 2. Test terminal runtime traceback exact line number with leading blank lines
exec_code = "\n\n\nx = 1 / 0\n"  # ZeroDivisionError at line 4
r2 = s.post(f"{BASE_URL}/api/terminal/start", json={"code": exec_code, "language": "Python"})
assert r2.status_code == 200, r2.text
exec_id = r2.json()["execution_id"]
time.sleep(1.0)
r2_out = s.get(f"{BASE_URL}/api/terminal/output?execution_id={exec_id}&offset=0")
out_txt = r2_out.json().get("output", "")
print("Test 2 (leading blank lines traceback):", repr(out_txt))
assert "line 4" in out_txt, f"Expected 'line 4' in traceback, got: {out_txt}"

# 3. Test fix-error + reanalysis updates line references cleanly
broken = "\ndef f(a)\n    return a / 0\n"
r3 = s.post(f"{BASE_URL}/api/review/", json={"code": broken, "language": "Python"})
findings = r3.json()["result"]["errors_found"]
syntax_finding = next(f for f in findings if f.get("line") == 2)
r_fix = s.post(f"{BASE_URL}/api/review/fix-error", json={"code": broken, "language": "Python", "finding": syntax_finding})
assert r_fix.status_code == 200 and r_fix.json().get("success")
fixed_code = r_fix.json()["fixed_code"]
r4 = s.post(f"{BASE_URL}/api/review/", json={"code": fixed_code, "language": "Python"})
new_lines = [e.get("line") for e in r4.json()["result"].get("errors_found", [])]
print("Test 3 (reanalysis after fix): remaining error lines =", new_lines)
assert 2 not in new_lines and 3 in new_lines, f"Expected line 2 fixed and line 3 remaining, got {new_lines}"

print("ALL API & LINE-ALIGNMENT CHECKS PASSED!")
