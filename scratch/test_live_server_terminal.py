"""
scratch/test_live_server_terminal.py
Tests the running Flask server on http://127.0.0.1:5000 over live HTTP.
"""
import urllib.request
import urllib.parse
import http.cookiejar
import json
import time
import sys

base_url = "http://127.0.0.1:5000"

# Setup cookie jar for session
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

# 1. Login to get authenticated session
login_data = urllib.parse.urlencode({
    "username": "eng_tester",
    "password": "SecurePass123!"
}).encode("utf-8")

print("1. Authenticating with server...")
# Fetch login page to get CSRF token
resp_login_page = opener.open(f"{base_url}/auth/login")
login_html = resp_login_page.read().decode()
import re
csrf_m = re.search(r'name="csrf_token"\s+value="([^"]+)"', login_html)
csrf_token = csrf_m.group(1) if csrf_m else ""

login_req = urllib.request.Request(
    f"{base_url}/auth/login",
    data=urllib.parse.urlencode({
        "identity": "eng_tester",
        "password": "SecurePass123!",
        "csrf_token": csrf_token
    }).encode("utf-8"),
    headers={"Content-Type": "application/x-www-form-urlencoded"}
)
res_login = opener.open(login_req)
print(f"   Logged in! Final URL: {res_login.geturl()}")

# 2. Start terminal session
py_code = (
    "name = input('Name: ')\n"
    "age = input('Age: ')\n"
    "print('LIVE USER:', name, 'is', age)\n"
)

start_req = urllib.request.Request(
    f"{base_url}/api/terminal/start",
    data=json.dumps({"code": py_code, "language": "Python"}).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
res_start = opener.open(start_req)
start_json = json.loads(res_start.read().decode())
exec_id = start_json["execution_id"]
print(f"2. Started live session: {exec_id}")

# 3. Poll for prompt
time.sleep(0.6)
res_out1 = opener.open(f"{base_url}/api/terminal/output?execution_id={exec_id}&offset=0")
out1_json = json.loads(res_out1.read().decode())
print(f"3. Output from process:\n{out1_json['output']}")
assert "Name: " in out1_json["output"]

# 4. Send name
in1_req = urllib.request.Request(
    f"{base_url}/api/terminal/input",
    data=json.dumps({"execution_id": exec_id, "input": "AntigravityUser"}).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
res_in1 = opener.open(in1_req)
print("4. Input 'AntigravityUser' sent!")

# 5. Poll for Age prompt
time.sleep(0.6)
res_out2 = opener.open(f"{base_url}/api/terminal/output?execution_id={exec_id}&offset=0")
out2_json = json.loads(res_out2.read().decode())
print(f"5. Output from process:\n{out2_json['output']}")
assert "Age: " in out2_json["output"]

# 6. Send age
in2_req = urllib.request.Request(
    f"{base_url}/api/terminal/input",
    data=json.dumps({"execution_id": exec_id, "input": "24"}).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
opener.open(in2_req)
print("6. Input '24' sent!")

# 7. Final output
time.sleep(0.8)
res_out3 = opener.open(f"{base_url}/api/terminal/output?execution_id={exec_id}&offset=0")
out3_json = json.loads(res_out3.read().decode())
print(f"\n7. Full Final Terminal Output:\n{out3_json['output']}")
assert "LIVE USER: AntigravityUser is 24" in out3_json["output"]
assert "Process finished with exit code 0" in out3_json["output"]

# 8. Test Java Multi-turn
java_code = (
    "import java.util.Scanner;\n"
    "public class Main {\n"
    "    public static void main(String[] args) {\n"
    "        Scanner sc = new Scanner(System.in);\n"
    "        System.out.print(\"Enter item: \");\n"
    "        System.out.flush();\n"
    "        String item = sc.nextLine();\n"
    "        System.out.print(\"Enter quantity: \");\n"
    "        System.out.flush();\n"
    "        int qty = sc.nextInt();\n"
    "        System.out.println(\"ORDER: \" + qty + \"x \" + item);\n"
    "    }\n"
    "}\n"
)
print("\n8. Starting Java interactive session...")
start_java_req = urllib.request.Request(
    f"{base_url}/api/terminal/start",
    data=json.dumps({"code": java_code, "language": "Java"}).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
res_start_java = opener.open(start_java_req)
start_java_json = json.loads(res_start_java.read().decode())
exec_java_id = start_java_json["execution_id"]
print(f"   Started Java live session: {exec_java_id}")

# Wait for compiler and initial prompt
time.sleep(1.8)
res_j_out1 = opener.open(f"{base_url}/api/terminal/output?execution_id={exec_java_id}&offset=0")
j_out1_json = json.loads(res_j_out1.read().decode())
print(f"   Java output:\n{j_out1_json['output']}")

# Send item
in_j1 = urllib.request.Request(
    f"{base_url}/api/terminal/input",
    data=json.dumps({"execution_id": exec_java_id, "input": "Laptop"}).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
opener.open(in_j1)
print("   Sent 'Laptop' to Java")

time.sleep(0.8)
res_j_out2 = opener.open(f"{base_url}/api/terminal/output?execution_id={exec_java_id}&offset=0")
j_out2_json = json.loads(res_j_out2.read().decode())
print(f"   Java output:\n{j_out2_json['output']}")

# Send quantity
in_j2 = urllib.request.Request(
    f"{base_url}/api/terminal/input",
    data=json.dumps({"execution_id": exec_java_id, "input": "3"}).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
opener.open(in_j2)
print("   Sent '3' to Java")

time.sleep(0.8)
res_j_out3 = opener.open(f"{base_url}/api/terminal/output?execution_id={exec_java_id}&offset=0")
j_out3_json = json.loads(res_j_out3.read().decode())
print(f"\n   Final Java Terminal Output:\n{j_out3_json['output']}")
assert "ORDER: 3x Laptop" in j_out3_json["output"]
assert "Process finished with exit code 0" in j_out3_json["output"]

print("\n=======================================================")
print("  LIVE HTTP SERVER INTERACTIVE TERMINAL TEST PASSED!   ")
print("=======================================================\n")
