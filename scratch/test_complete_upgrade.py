"""
scratch/test_complete_upgrade.py
End-to-End Multi-Language Verification Suite for AI Code Review System.
Tests:
1. Python execution & stdin
2. C compilation & execution (GCC)
3. C++ compilation & execution (G++)
4. Java compilation & execution (javac / java)
5. JavaScript execution (Node.js)
6. HTML DOM validation
7. CSS Syntax validation
8. 6-Layer Bug Detector (all 8 fields + layer + confirmed_error)
9. Smart Debugging reproduction & fix verification
10. Tools: Language Converter, Test Case Generator, Optimizer, Security Scanner
11. 500+ line terminal output generation
"""

import os
import sys
import json
import time

# Ensure workspace root is in python path
sys.path.insert(0, r"c:\ai code review")

from app.services.docker_executor import DockerExecutionManager
from app.services.compiler_finder import resolve_binary, validate_html_code, validate_css_code
from app.services.code_analyzer import CodeAnalyzer
from app.services.code_corrector import CodeCorrector

results = {}

def report(name, status, details=""):
    results[name] = {"status": status, "details": details}
    icon = "✅" if status == "PASS" else "❌"
    print(f"{icon} [{status}] {name}")
    if details:
        print(f"    Details: {details}")

print("======================================================================")
print("  STARTING END-TO-END VERIFICATION SUITE")
print("======================================================================")

# ---------------------------------------------------------------------------
# 1. Python Execution
# ---------------------------------------------------------------------------
py_code = """
import sys
data = [1, 2, 3, 4, 5]
sq = [x**2 for x in data]
print(f"Squares: {sq}")
"""
res = DockerExecutionManager.execute_code(py_code, "Python")
if res.get("exit_code") == 0 and "Squares: [1, 4, 9, 16, 25]" in res.get("stdout", ""):
    report("1. Python 3.14 Execution", "PASS", res.get("stdout", "").strip())
else:
    report("1. Python 3.14 Execution", "FAIL", f"Exit {res.get('exit_code')}, err: {res.get('stderr')}")

# Python with Stdin Input
py_stdin = """
name = input()
age = input()
print(f"User: {name}, Age: {age}")
"""
res = DockerExecutionManager.execute_code(py_stdin, "Python", stdin_input="Antigravity\n21\n")
if res.get("exit_code") == 0 and "User: Antigravity, Age: 21" in res.get("stdout", ""):
    report("2. Python Interactive Stdin", "PASS", res.get("stdout", "").strip())
else:
    report("2. Python Interactive Stdin", "FAIL", f"Exit {res.get('exit_code')}, err: {res.get('stderr')}")

# ---------------------------------------------------------------------------
# 2. C Compilation & Execution (MinGW GCC)
# ---------------------------------------------------------------------------
c_code = """
#include <stdio.h>
int main(void) {
    int sum = 0;
    for (int i = 1; i <= 10; i++) sum += i;
    printf("C Sum: %d\\n", sum);
    return 0;
}
"""
res = DockerExecutionManager.execute_code(c_code, "C")
if res.get("exit_code") == 0 and "C Sum: 55" in res.get("stdout", ""):
    report("3. C MinGW GCC Compilation & Execution", "PASS", res.get("stdout", "").strip())
else:
    report("3. C MinGW GCC Compilation & Execution", "FAIL", f"Exit {res.get('exit_code')}, err: {res.get('stderr')}")

# ---------------------------------------------------------------------------
# 3. C++ Compilation & Execution (MinGW G++)
# ---------------------------------------------------------------------------
cpp_code = """
#include <iostream>
#include <vector>
#include <numeric>
int main() {
    std::vector<int> nums = {10, 20, 30, 40};
    int total = std::accumulate(nums.begin(), nums.end(), 0);
    std::cout << "CPP Total: " << total << std::endl;
    return 0;
}
"""
res = DockerExecutionManager.execute_code(cpp_code, "C++")
if res.get("exit_code") == 0 and "CPP Total: 100" in res.get("stdout", ""):
    report("4. C++ MinGW G++ Compilation & Execution", "PASS", res.get("stdout", "").strip())
else:
    report("4. C++ MinGW G++ Compilation & Execution", "FAIL", f"Exit {res.get('exit_code')}, err: {res.get('stderr')}")

# ---------------------------------------------------------------------------
# 4. Java Compilation & Execution (JDK 25 javac & java)
# ---------------------------------------------------------------------------
java_code = """
public class Solution {
    public static void main(String[] args) {
        int fact = 1;
        for (int i = 1; i <= 5; i++) fact *= i;
        System.out.println("Java Factorial: " + fact);
    }
}
"""
res = DockerExecutionManager.execute_code(java_code, "Java")
if res.get("exit_code") == 0 and "Java Factorial: 120" in res.get("stdout", ""):
    report("5. Java 25 Compilation & Execution", "PASS", res.get("stdout", "").strip())
else:
    report("5. Java 25 Compilation & Execution", "FAIL", f"Exit {res.get('exit_code')}, err: {res.get('stderr')}")

# ---------------------------------------------------------------------------
# 5. JavaScript Execution (Node.js)
# ---------------------------------------------------------------------------
js_code = """
const arr = [1, 2, 3, 4, 5];
const product = arr.reduce((acc, x) => acc * x, 1);
console.log(`JS Product: ${product}`);
"""
res = DockerExecutionManager.execute_code(js_code, "JavaScript")
if res.get("exit_code") == 0 and "JS Product: 120" in res.get("stdout", ""):
    report("6. JavaScript Node.js Execution", "PASS", res.get("stdout", "").strip())
else:
    report("6. JavaScript Node.js Execution", "FAIL", f"Exit {res.get('exit_code')}, err: {res.get('stderr')}")

# ---------------------------------------------------------------------------
# 6. HTML DOM & Structure Validation
# ---------------------------------------------------------------------------
bad_html = """<!DOCTYPE html>
<html>
<head><title>Test</title></head>
<body>
    <div id="wrapper">
        <p>Paragraph without closing tag
        <div id="wrapper">Duplicate ID here</div>
    </span>
</body>
</html>"""
html_res = validate_html_code(bad_html)
if not html_res.get("valid") and len(html_res.get("errors", [])) >= 2:
    report("7. HTML DOM & Tag Validation", "PASS", f"Detected {len(html_res['errors'])} DOM errors as expected.")
else:
    report("7. HTML DOM & Tag Validation", "FAIL", f"Validation returned {html_res}")

# ---------------------------------------------------------------------------
# 7. CSS Syntax & Rule Validation
# ---------------------------------------------------------------------------
bad_css = """
.card {
    background-color: #ffffff
    padding: 16px;
    border-radius: 8px;
"""
css_res = validate_css_code(bad_css)
if not css_res.get("valid") and len(css_res.get("errors", [])) >= 1:
    report("8. CSS3 Syntax & Rule Validation", "PASS", f"Detected {len(css_res['errors'])} CSS errors as expected.")
else:
    report("8. CSS3 Syntax & Rule Validation", "FAIL", f"Validation returned {css_res}")

# ---------------------------------------------------------------------------
# 8. 6-Layer Bug Detector Verification
# ---------------------------------------------------------------------------
test_buggy_python = """
def calculate_metrics(values, history=[]):
    x is 10
    total = sum(values) / 0
    for i in range(len(values) + 1):
        print(values[i])
    f = open("log.txt")
    print(unknown_symbol)
    return total
    print("Unreachable after return")
"""

analysis = CodeAnalyzer.analyze_code(test_buggy_python, "Python")
findings = analysis.get("findings", [])

# Verify all 8 fields + layer + confirmed_error are present
required_fields = [
    "title", "severity", "layer", "line", "column", "problematic_code",
    "why_it_is_a_problem", "how_it_affects_execution", "suggested_correction",
    "explanation", "confirmed_error"
]

all_fields_present = True
missing_field_info = ""

for idx, f in enumerate(findings):
    for rf in required_fields:
        if rf not in f:
            all_fields_present = False
            missing_field_info = f"Finding #{idx} missing field: {rf}"
            break
    if not all_fields_present:
        break

detected_layers = {f.get("layer") for f in findings}

if all_fields_present and len(findings) >= 5 and "Logical" in detected_layers and "Runtime" in detected_layers and "Semantic" in detected_layers:
    report("9. 6-Layer Bug Detector (8-Field Schema & Layers)", "PASS", f"Found {len(findings)} defects across layers: {sorted(list(detected_layers))}")
else:
    report("9. 6-Layer Bug Detector (8-Field Schema & Layers)", "FAIL", f"All fields: {all_fields_present}, err: {missing_field_info}, layers: {detected_layers}")

# ---------------------------------------------------------------------------
# 9. Smart Debugging Mode (Reproduction & Fix Verification in Sandbox)
# ---------------------------------------------------------------------------
buggy_snippet = """
def divide_items():
    a = 10
    b = 0
    return a / b

print(divide_items())
"""

# Test CodeCorrector and sandbox reproduction
run_res = DockerExecutionManager.execute_code(buggy_snippet, "Python")
has_reproduced = (run_res.get("exit_code") != 0 and "ZeroDivisionError" in run_res.get("stderr", ""))

static_bug = CodeAnalyzer.analyze_code(buggy_snippet, "Python")
corrections = CodeCorrector.fix_all_safe_errors(buggy_snippet, "Python", static_bug.get("findings", []))
fixed_code = corrections.get("fixed_code", "")

fixed_run = DockerExecutionManager.execute_code(fixed_code, "Python")
fix_verified = (fixed_run.get("exit_code") == 0)

if has_reproduced and fix_verified:
    report("10. Smart Debugging Mode (Reproduce & Sandbox Verify)", "PASS", f"Before: Exit {run_res['exit_code']} (ZeroDivisionError) -> After: Exit 0 (Output: {fixed_run.get('stdout','').strip()})")
else:
    report("10. Smart Debugging Mode (Reproduce & Sandbox Verify)", "FAIL", f"Reproduced: {has_reproduced}, Fix verified: {fix_verified}, fixed_run exit: {fixed_run.get('exit_code')}")

# ---------------------------------------------------------------------------
# 10. Large Terminal Output Test (500+ Lines)
# ---------------------------------------------------------------------------
large_output_code = """
for i in range(1, 550):
    print(f"Line {i:04d}: System execution audit verification record - status ACTIVE")
print("COMPLETE_AUDIT_STREAM_END")
"""
res_large = DockerExecutionManager.execute_code(large_output_code, "Python")
line_count = len(res_large.get("stdout", "").splitlines())
if res_large.get("exit_code") == 0 and line_count >= 550 and "COMPLETE_AUDIT_STREAM_END" in res_large.get("stdout", ""):
    report("11. Large Terminal Output (500+ Lines Preserved)", "PASS", f"Streamed and captured {line_count} lines without truncation.")
else:
    report("11. Large Terminal Output (500+ Lines Preserved)", "FAIL", f"Exit {res_large.get('exit_code')}, line count: {line_count}")

# ---------------------------------------------------------------------------
# 11. Tools API Endpoints (Via Flask Test Client)
# ---------------------------------------------------------------------------
from app import create_app
flask_app = create_app()

with flask_app.test_client() as client:
    # Test Language Converter
    conv_res = client.post("/api/tools/convert-language", json={
        "code": "def greet(name):\n    return f'Hello, {name}'",
        "source_language": "Python",
        "target_language": "JavaScript"
    })
    c_data = conv_res.get_json() or {}
    if conv_res.status_code == 200 and c_data.get("success"):
        report("12. Tools: Language Converter (Python to JS)", "PASS", f"Status 200, converted_code length: {len(c_data.get('converted_code', ''))}")
    else:
        report("12. Tools: Language Converter (Python to JS)", "FAIL", f"Status {conv_res.status_code}, error: {c_data.get('error')}")

    # Test Language Converter with HTML to JSX / Component
    html_conv = client.post("/api/tools/convert-language", json={
        "code": "<div class='container'><h1 id='title'>Welcome</h1><button onclick='alert(1)'>Click</button></div>",
        "source_language": "HTML",
        "target_language": "JavaScript"
    })
    h_data = html_conv.get_json() or {}
    if html_conv.status_code == 200 and h_data.get("success"):
        report("13. Tools: Markup/Styling Converter (HTML to React/JS)", "PASS", f"Status 200, output length: {len(h_data.get('converted_code', ''))}")
    else:
        report("13. Tools: Markup/Styling Converter (HTML to React/JS)", "FAIL", f"Status {html_conv.status_code}")

    # Test Unit Test Case Generator
    testgen_res = client.post("/api/tools/generate-tests", json={
        "code": "def add(a, b):\n    return a + b\n\ndef multiply(a, b):\n    return a * b",
        "language": "Python"
    })
    tg_data = testgen_res.get_json() or {}
    if testgen_res.status_code == 200 and tg_data.get("success") and "test" in str(tg_data.get("test_code", "")).lower():
        report("14. Tools: Unit Test Generator", "PASS", f"Generated test code ({len(tg_data.get('test_code', ''))} chars)")
    else:
        report("14. Tools: Unit Test Generator", "FAIL", f"Status {testgen_res.status_code}, error: {tg_data.get('error')}")

    # Test Security Scanner
    sec_res = client.post("/api/tools/security-scan", json={
        "code": "import os\ncmd = input()\nos.system(cmd)",
        "language": "Python"
    })
    s_data = sec_res.get_json() or {}
    if sec_res.status_code == 200 and s_data.get("success"):
        report("15. Tools: OWASP Security Vulnerability Scanner", "PASS", f"Scan completed, report length: {len(str(s_data.get('report', '')))}")
    else:
        report("15. Tools: OWASP Security Vulnerability Scanner", "FAIL", f"Status {sec_res.status_code}")

    # Test Code Optimizer
    opt_res = client.post("/api/tools/optimize-code", json={
        "code": "def find_duplicates(arr):\n    res = []\n    for i in range(len(arr)):\n        for j in range(i+1, len(arr)):\n            if arr[i] == arr[j] and arr[i] not in res:\n                res.append(arr[i])\n    return res",
        "language": "Python"
    })
    o_data = opt_res.get_json() or {}
    if opt_res.status_code == 200 and o_data.get("success"):
        report("16. Tools: Algorithmic Optimizer (Big-O)", "PASS", f"Optimization completed, report length: {len(str(o_data.get('optimization', '')))}")
    else:
        report("16. Tools: Algorithmic Optimizer (Big-O)", "FAIL", f"Status {opt_res.status_code}")

print("\n======================================================================")
pass_count = sum(1 for r in results.values() if r["status"] == "PASS")
fail_count = sum(1 for r in results.values() if r["status"] == "FAIL")
print(f"  VERIFICATION SUITE COMPLETE: {pass_count} PASSED, {fail_count} FAILED (Total: {len(results)})")
print("======================================================================")
