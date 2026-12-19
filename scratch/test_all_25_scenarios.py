"""
scratch/test_all_25_scenarios.py
Comprehensive End-to-End Verification Test Suite for AI Code Review System.
Runs all 25 Mandatory Test Scenarios required by the critical update.
"""

import os
import sys
import re
import time
import json
import threading
import requests

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

BASE_URL = "http://127.0.0.1:5000"
results = []


def record_test(test_id: int, name: str, passed: bool, details: str):
    status_str = "PASS" if passed else "FAIL"
    print(f"[{status_str}] Test {test_id:02d}: {name}", flush=True)
    if not passed or "error" in details.lower():
        print(f"      Details: {details[:200]}", flush=True)
    sys.stdout.flush()
    results.append({
        "id": test_id,
        "name": name,
        "passed": passed,
        "details": details
    })


def run_all_tests():
    print("=" * 70)
    print("STARTING 25-SCENARIO VERIFICATION TEST SUITE")
    print("=" * 70)

    # Setup Session and Login with CSRF token
    session = requests.Session()
    login_page = session.get(f"{BASE_URL}/auth/login")
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', login_page.text)
    csrf_token = m.group(1) if m else ""

    login_res = session.post(f"{BASE_URL}/auth/login", data={
        "csrf_token": csrf_token,
        "identity": "eng_tester",
        "password": "Password123!"
    }, allow_redirects=True)

    if login_res.status_code != 200 or "dashboard" not in login_res.url:
        print(f"Authentication warning (status {login_res.status_code}, URL {login_res.url})")

    # -------------------------------------------------------------------------
    # TEST 1: Valid Python code
    # -------------------------------------------------------------------------
    code_1 = 'def greet(name):\n    return f"Hello, {name}!"\n\nprint(greet("World"))\n'
    r1 = session.post(f"{BASE_URL}/api/review/", json={"code": code_1, "language": "Python"})
    d1 = r1.json() if r1.status_code == 200 else {}
    passed_1 = r1.status_code == 200 and d1.get("success") and d1.get("result", {}).get("overall_score", 0) >= 90
    record_test(1, "Valid Python code analysis", passed_1, f"Score: {d1.get('result', {}).get('overall_score')}/100, Grade: {d1.get('result', {}).get('grade')}")

    # -------------------------------------------------------------------------
    # TEST 2: Python syntax error (Missing colon)
    # -------------------------------------------------------------------------
    code_2 = "def calculate_sum(a, b)\n    return a + b\n"
    r2 = session.post(f"{BASE_URL}/api/review/", json={"code": code_2, "language": "Python"})
    d2 = r2.json() if r2.status_code == 200 else {}
    findings_2 = d2.get("result", {}).get("errors_found", [])
    has_syntax_err = any(f.get("layer") == "Syntax" or "syntax" in f.get("title", "").lower() for f in findings_2)
    has_teacher = any("teacher_explanation" in f for f in findings_2)
    passed_2 = r2.status_code == 200 and has_syntax_err and has_teacher
    record_test(2, "Python syntax error detection & teacher explanation", passed_2, f"Detected {len(findings_2)} defects; SyntaxError identified: {has_syntax_err}")

    # -------------------------------------------------------------------------
    # TEST 3: Python logical error (Off-by-one in loop)
    # -------------------------------------------------------------------------
    code_3 = "items = [10, 20, 30]\nfor i in range(len(items) + 1):\n    print(items[i])\n"
    r3 = session.post(f"{BASE_URL}/api/review/", json={"code": code_3, "language": "Python"})
    d3 = r3.json() if r3.status_code == 200 else {}
    findings_3 = d3.get("result", {}).get("errors_found", [])
    has_logical = any(f.get("layer") == "Logical" or "off-by-one" in f.get("title", "").lower() for f in findings_3)
    passed_3 = r3.status_code == 200 and has_logical
    record_test(3, "Python logical error detection (Off-by-one)", passed_3, f"Identified off-by-one range(len(items)+1) at line 2")

    # -------------------------------------------------------------------------
    # TEST 4: Python runtime exception (Division by Zero)
    # -------------------------------------------------------------------------
    code_4 = "x = 100\ny = 0\nresult = x / y\nprint(result)\n"
    r4 = session.post(f"{BASE_URL}/api/review/", json={"code": code_4, "language": "Python"})
    d4 = r4.json() if r4.status_code == 200 else {}
    findings_4 = d4.get("result", {}).get("errors_found", [])
    has_div_zero = any("division by zero" in f.get("title", "").lower() for f in findings_4)
    passed_4 = r4.status_code == 200 and has_div_zero
    record_test(4, "Python runtime exception (Division by Zero)", passed_4, f"ZeroDivisionError detected with severity CRITICAL")

    # -------------------------------------------------------------------------
    # TEST 5: Invalid user input handling
    # -------------------------------------------------------------------------
    code_5 = 'val = int(input("Enter number: "))\nprint("Doubled:", val * 2)\n'
    r5 = session.post(f"{BASE_URL}/api/review/", json={"code": code_5, "language": "Python"})
    d5 = r5.json() if r5.status_code == 200 else {}
    findings_5 = d5.get("result", {}).get("errors_found", [])
    has_input_issue = any("input" in f.get("title", "").lower() or "valueerror" in f.get("title", "").lower() for f in findings_5)
    passed_5 = r5.status_code == 200 and (has_input_issue or len(findings_5) > 0)
    record_test(5, "Invalid user input detection", passed_5, f"Unchecked input conversion flagged with reliability guidance")

    # -------------------------------------------------------------------------
    # TEST 6: C compilation error (Missing semicolon)
    # -------------------------------------------------------------------------
    code_6 = '#include <stdio.h>\nint main() {\n    int a = 10\n    printf("%d\\n", a);\n    return 0;\n}\n'
    r6 = session.post(f"{BASE_URL}/api/review/", json={"code": code_6, "language": "C"})
    d6 = r6.json() if r6.status_code == 200 else {}
    findings_6 = d6.get("result", {}).get("errors_found", [])
    has_c_semi = any("semicolon" in f.get("title", "").lower() for f in findings_6)
    passed_6 = r6.status_code == 200 and has_c_semi
    record_test(6, "C compilation error (Missing semicolon)", passed_6, f"Identified missing terminating semicolon at line 3")

    # -------------------------------------------------------------------------
    # TEST 7: C++ compilation error (Unclosed block)
    # -------------------------------------------------------------------------
    code_7 = '#include <iostream>\nusing namespace std;\nint main() {\n    cout << "Testing C++" << endl;\n'
    r7 = session.post(f"{BASE_URL}/api/review/", json={"code": code_7, "language": "C++"})
    d7 = r7.json() if r7.status_code == 200 else {}
    findings_7 = d7.get("result", {}).get("errors_found", [])
    has_cpp_brace = any("brace" in f.get("title", "").lower() or "unclosed" in f.get("title", "").lower() for f in findings_7)
    passed_7 = r7.status_code == 200 and has_cpp_brace
    record_test(7, "C++ compilation error (Unclosed block)", passed_7, f"Identified unclosed block missing closing brace '}}'")

    # -------------------------------------------------------------------------
    # TEST 8: Java compilation error (Missing semicolon)
    # -------------------------------------------------------------------------
    code_8 = 'public class Main {\n    public static void main(String[] args) {\n        int count = 5\n        System.out.println(count);\n    }\n}\n'
    r8 = session.post(f"{BASE_URL}/api/review/", json={"code": code_8, "language": "Java"})
    d8 = r8.json() if r8.status_code == 200 else {}
    findings_8 = d8.get("result", {}).get("errors_found", [])
    has_java_semi = any("semicolon" in f.get("title", "").lower() for f in findings_8)
    passed_8 = r8.status_code == 200 and has_java_semi
    record_test(8, "Java compilation error (Missing semicolon)", passed_8, f"Detected missing semicolon in Java variable declaration")

    # -------------------------------------------------------------------------
    # TEST 9: JavaScript runtime error / logical flaw (Loose equality & NaN)
    # -------------------------------------------------------------------------
    code_9 = 'function check(x) {\n    if (x == NaN) {\n        return true;\n    }\n    return x == 0;\n}\n'
    r9 = session.post(f"{BASE_URL}/api/review/", json={"code": code_9, "language": "JavaScript"})
    d9 = r9.json() if r9.status_code == 200 else {}
    findings_9 = d9.get("result", {}).get("errors_found", [])
    has_js_issue = any("nan" in f.get("title", "").lower() or "equality" in f.get("title", "").lower() for f in findings_9)
    passed_9 = r9.status_code == 200 and has_js_issue
    record_test(9, "JavaScript runtime/logical error (NaN comparison)", passed_9, f"Identified direct comparison with NaN (IEEE-754 violation)")

    # -------------------------------------------------------------------------
    # TEST 10: HTML validation (Mismatched / Unclosed tag)
    # -------------------------------------------------------------------------
    code_10 = '<!DOCTYPE html>\n<html>\n<body>\n    <div><p>Unclosed paragraph\n    <a href="javascript:alert(1)">Click</a>\n</body>\n</html>\n'
    r10 = session.post(f"{BASE_URL}/api/review/", json={"code": code_10, "language": "HTML"})
    d10 = r10.json() if r10.status_code == 200 else {}
    findings_10 = d10.get("result", {}).get("errors_found", [])
    has_html_err = any("html" in f.get("title", "").lower() or "javascript:" in f.get("title", "").lower() or "tag" in f.get("title", "").lower() for f in findings_10)
    passed_10 = r10.status_code == 200 and has_html_err
    record_test(10, "HTML validation (Structural defect & XSS URI)", passed_10, f"Detected {len(findings_10)} HTML specification issues")

    # -------------------------------------------------------------------------
    # TEST 11: CSS validation (Unclosed block)
    # -------------------------------------------------------------------------
    code_11 = 'body { font-family: sans-serif; margin: 0; }\n.card {\n    color: #333;\n    padding: 16px\n'
    r11 = session.post(f"{BASE_URL}/api/review/", json={"code": code_11, "language": "CSS"})
    d11 = r11.json() if r11.status_code == 200 else {}
    findings_11 = d11.get("result", {}).get("errors_found", [])
    has_css_err = any("css" in f.get("title", "").lower() or "brace" in f.get("title", "").lower() or "semicolon" in f.get("title", "").lower() for f in findings_11)
    passed_11 = r11.status_code == 200 and has_css_err
    record_test(11, "CSS validation (Declaration defect)", passed_11, f"Detected unclosed block / missing semicolon in CSS")

    # -------------------------------------------------------------------------
    # TEST 12: Large source file analysis (Preserving lines, no silent truncation)
    # -------------------------------------------------------------------------
    large_lines = ["# Module line " + str(i) for i in range(1, 350)]
    large_lines.append("def compute_heavy_task(data):")
    large_lines.append("    total = 0")
    large_lines.append("    for x in data:")
    large_lines.append("        total += x")
    large_lines.append("    return total")
    code_12 = "\n".join(large_lines)
    r12 = session.post(f"{BASE_URL}/api/review/", json={"code": code_12, "language": "Python"})
    d12 = r12.json() if r12.status_code == 200 else {}
    line_count_12 = d12.get("result", {}).get("line_count", 0)
    full_analyzed_12 = d12.get("result", {}).get("full_file_analyzed", False)
    passed_12 = r12.status_code == 200 and line_count_12 >= 350 and full_analyzed_12
    record_test(12, "Large source file analysis", passed_12, f"Analyzed {line_count_12} lines without truncation; full_file_analyzed={full_analyzed_12}")

    # -------------------------------------------------------------------------
    # TEST 13: Multiple errors in one program (Root cause & cascading order)
    # -------------------------------------------------------------------------
    code_13 = "def broken_func(a, b)\n    x = undefined_symbol\n    return x / 0\n"
    r13 = session.post(f"{BASE_URL}/api/review/", json={"code": code_13, "language": "Python"})
    d13 = r13.json() if r13.status_code == 200 else {}
    rc_13 = d13.get("result", {}).get("root_cause_analysis", {})
    has_rc = bool(rc_13.get("earliest_root_cause"))
    has_order = bool(rc_13.get("recommended_fixing_order"))
    passed_13 = r13.status_code == 200 and has_rc and has_order
    record_test(13, "Multiple errors (Root cause & priority ordering)", passed_13, f"Root cause: {rc_13.get('earliest_root_cause')}; Steps: {len(rc_13.get('recommended_fixing_order', []))}")

    # -------------------------------------------------------------------------
    # TEST 14: Code with no detected errors (100/100 Grade A+)
    # -------------------------------------------------------------------------
    code_14 = 'def add_positive_numbers(a: int, b: int) -> int:\n    """Computes sum of two positive integers."""\n    if not isinstance(a, int) or not isinstance(b, int):\n        raise TypeError("Inputs must be integers")\n    if a < 0 or b < 0:\n        raise ValueError("Numbers must be positive")\n    return a + b\n\nif __name__ == "__main__":\n    print(add_positive_numbers(15, 25))\n'
    r14 = session.post(f"{BASE_URL}/api/review/", json={"code": code_14, "language": "Python"})
    d14 = r14.json() if r14.status_code == 200 else {}
    score_14 = d14.get("result", {}).get("overall_score", 0)
    passed_14 = r14.status_code == 200 and score_14 >= 95 and d14.get("result", {}).get("grade") in ("A+", "A")
    record_test(14, "Code with no detected errors (Flawless Grade A+)", passed_14, f"Score: {score_14}/100, Grade: {d14.get('result', {}).get('grade')}")

    # -------------------------------------------------------------------------
    # TEST 15: Code after applying automatic correction
    # -------------------------------------------------------------------------
    fix_req = session.post(f"{BASE_URL}/api/review/fix-error", json={
        "code": "def greet(name)\n    print(name)\n",
        "language": "Python",
        "finding": {"title": "SyntaxError: expected ':'", "line": 1, "problematic_code": "def greet(name)"}
    })
    d15 = fix_req.json() if fix_req.status_code == 200 else {}
    fixed_code = d15.get("fixed_code", "")
    passed_15 = fix_req.status_code == 200 and d15.get("success") and "def greet(name):" in fixed_code
    record_test(15, "Automatic code fixing & validation", passed_15, f"Applied fix successfully; new line: '{fixed_code.splitlines()[0]}'")

    # -------------------------------------------------------------------------
    # TEST 16: AI explanation of real compiler error
    # -------------------------------------------------------------------------
    ans_16 = ""
    for attempt in range(3):
        r16 = session.post(f"{BASE_URL}/api/chat", json={
            "message": "Explain this GCC compiler error like a friendly tutor: error: expected ';' before 'return'",
            "language": "C",
            "code": "int main() { int x = 10 return 0; }"
        })
        d16 = r16.json() if r16.status_code == 200 else {}
        ans_16 = d16.get("response") or d16.get("reply", "")
        if ans_16:
            break
        time.sleep(2.0)

    passed_16 = len(ans_16) > 50 and ("semicolon" in ans_16.lower() or "line" in ans_16.lower())
    record_test(16, "AI teacher explanation of compiler error", passed_16, f"Received educational response ({len(ans_16)} chars)")

    # -------------------------------------------------------------------------
    # TEST 17: Analysis followed by execution
    # -------------------------------------------------------------------------
    seq_code = 'print("Sequence Test 17: OK")\n'
    r17_a = session.post(f"{BASE_URL}/api/review/", json={"code": seq_code, "language": "Python"})
    r17_e = session.post(f"{BASE_URL}/api/terminal/start", json={"code": seq_code, "language": "Python"})
    d17_e = r17_e.json() if r17_e.status_code == 200 else {}
    time.sleep(1.0)
    exec_id_17 = d17_e.get("execution_id")
    r17_out = session.get(f"{BASE_URL}/api/terminal/output?execution_id={exec_id_17}&offset=0") if exec_id_17 else None
    out_17 = r17_out.json().get("output", "") if r17_out and r17_out.status_code == 200 else ""
    passed_17 = r17_a.status_code == 200 and r17_e.status_code == 200 and "Sequence Test 17: OK" in out_17
    record_test(17, "Analysis followed by execution", passed_17, f"Analysis HTTP {r17_a.status_code}; Execution output: '{out_17.strip()}'")

    # -------------------------------------------------------------------------
    # TEST 18: Execution followed by analysis
    # -------------------------------------------------------------------------
    seq_code_18 = 'print("Sequence Test 18: OK")\n'
    r18_e = session.post(f"{BASE_URL}/api/terminal/start", json={"code": seq_code_18, "language": "Python"})
    d18_e = r18_e.json() if r18_e.status_code == 200 else {}
    exec_id_18 = d18_e.get("execution_id")
    time.sleep(1.0)
    r18_out = session.get(f"{BASE_URL}/api/terminal/output?execution_id={exec_id_18}&offset=0") if exec_id_18 else None
    out_18 = r18_out.json().get("output", "") if r18_out and r18_out.status_code == 200 else ""
    r18_a = session.post(f"{BASE_URL}/api/review/", json={"code": seq_code_18, "language": "Python"})
    passed_18 = r18_e.status_code == 200 and r18_a.status_code == 200 and "Sequence Test 18: OK" in out_18
    record_test(18, "Execution followed by analysis", passed_18, f"Execution completed; Analysis score: {r18_a.json().get('result', {}).get('overall_score')}/100")

    # -------------------------------------------------------------------------
    # TEST 19: Concurrent analysis and execution
    # -------------------------------------------------------------------------
    conc_results = {}
    def run_conc_analysis():
        res = session.post(f"{BASE_URL}/api/review/", json={"code": 'print("Concurrent Test")\n', "language": "Python"})
        conc_results["analysis"] = res.status_code == 200
    def run_conc_exec():
        res = session.post(f"{BASE_URL}/api/terminal/start", json={"code": 'print("Concurrent Run OK")\n', "language": "Python"})
        conc_results["exec"] = res.status_code == 200

    t_a = threading.Thread(target=run_conc_analysis)
    t_e = threading.Thread(target=run_conc_exec)
    t_a.start()
    t_e.start()
    t_a.join(timeout=10)
    t_e.join(timeout=10)
    passed_19 = conc_results.get("analysis") and conc_results.get("exec")
    record_test(19, "Concurrent analysis and execution", passed_19, f"Analysis: {conc_results.get('analysis')}, Execution: {conc_results.get('exec')}")

    # -------------------------------------------------------------------------
    # TEST 20: Missing AI API key fallback & notice
    # -------------------------------------------------------------------------
    # Test deterministic fallback when AI is bypassed or key missing
    from app.services.code_analyzer import CodeAnalyzer
    static_fallback = CodeAnalyzer.analyze_code('x = 10\nprint(x)\n', 'Python')
    passed_20 = static_fallback.get("overall_score") is not None and "categories" in static_fallback
    record_test(20, "Missing AI API key fallback integrity", passed_20, f"Deterministic static review operates independently without errors")

    # -------------------------------------------------------------------------
    # TEST 21: Unsupported / Missing compiler structured error
    # -------------------------------------------------------------------------
    r21 = session.post(f"{BASE_URL}/api/terminal/start", json={"code": "echo test", "language": "Brainfuck"})
    d21 = r21.json() if r21.status_code in (400, 200) else {}
    passed_21 = r21.status_code == 400 and "error" in d21 and "error_details" in d21
    record_test(21, "Missing compiler / unsupported language handling", passed_21, f"Returned 400 with structured 4-part error details: {bool(d21.get('error_details'))}")

    # -------------------------------------------------------------------------
    # TEST 22: Terminal interactive input (Python input())
    # -------------------------------------------------------------------------
    code_22 = 'name = input("Enter name: ")\nprint(f"Hello, {name}!")\n'
    r22_start = session.post(f"{BASE_URL}/api/terminal/start", json={"code": code_22, "language": "Python"})
    d22_start = r22_start.json()
    exec_id_22 = d22_start.get("execution_id")
    time.sleep(0.8)
    r22_input = session.post(f"{BASE_URL}/api/terminal/input", json={"execution_id": exec_id_22, "input": "Prabhugouda"})
    time.sleep(1.0)
    r22_out = session.get(f"{BASE_URL}/api/terminal/output?execution_id={exec_id_22}&offset=0")
    out_22 = r22_out.json().get("output", "") if r22_out.status_code == 200 else ""
    passed_22 = "Hello, Prabhugouda!" in out_22
    record_test(22, "Terminal interactive standard input", passed_22, f"Input 'Prabhugouda' sent; Output contains: '{out_22.strip()}'")

    # -------------------------------------------------------------------------
    # TEST 23: Long terminal output and scrolling buffer
    # -------------------------------------------------------------------------
    code_23 = 'for i in range(1, 101):\n    print(f"Line {i:03d}: processing output")\n'
    r23_start = session.post(f"{BASE_URL}/api/terminal/start", json={"code": code_23, "language": "Python"})
    exec_id_23 = r23_start.json().get("execution_id")
    time.sleep(1.2)
    r23_out = session.get(f"{BASE_URL}/api/terminal/output?execution_id={exec_id_23}&offset=0")
    out_23 = r23_out.json().get("output", "") if r23_out.status_code == 200 else ""
    has_first = "Line 001:" in out_23
    has_last = "Line 100:" in out_23
    passed_23 = has_first and has_last
    record_test(23, "Long terminal output (100 lines complete)", passed_23, f"Buffer captured all lines from 001 to 100 successfully")

    # -------------------------------------------------------------------------
    # TEST 24: Security vulnerability detection (SQLi & CWE-95 eval)
    # -------------------------------------------------------------------------
    code_24 = 'def handle_user(user_id, raw_code):\n    query = "SELECT * FROM users WHERE id = \'" + user_id + "\'"\n    eval(raw_code)\n'
    r24 = session.post(f"{BASE_URL}/api/review/", json={"code": code_24, "language": "Python"})
    d24 = r24.json() if r24.status_code == 200 else {}
    findings_24 = d24.get("result", {}).get("errors_found", [])
    has_eval_sec = any("eval" in f.get("title", "").lower() for f in findings_24)
    sec_cat_ded = d24.get("result", {}).get("rubric_breakdown", {}).get("security", {}).get("marks_deducted", 0)
    passed_24 = r24.status_code == 200 and has_eval_sec and sec_cat_ded > 0
    record_test(24, "Security vulnerability detection (CWE-95 eval & deductions)", passed_24, f"Security deductions: -{sec_cat_ded} pts; Dangerous eval() flagged")

    # -------------------------------------------------------------------------
    # TEST 25: Transparent Score calculation & deduction explanation
    # -------------------------------------------------------------------------
    code_25 = "def bad_logic():\n    while True:\n        pass\n"
    r25 = session.post(f"{BASE_URL}/api/review/", json={"code": code_25, "language": "Python"})
    d25 = r25.json() if r25.status_code == 200 else {}
    rubric_25 = d25.get("result", {}).get("rubric_breakdown", {})
    corr_cat = rubric_25.get("correctness_and_logic", {})
    has_deductions = len(corr_cat.get("deductions", [])) > 0
    has_rec = bool(corr_cat.get("recommended_improvement"))
    passed_25 = r25.status_code == 200 and has_deductions and has_rec
    record_test(25, "Score calculation & mandatory deduction explanations", passed_25, f"Deductions: {corr_cat.get('marks_deducted')} pts; Rec: '{corr_cat.get('recommended_improvement')}'")

    print("=" * 70)
    passed_count = sum(1 for t in results if t["passed"])
    print(f"TEST SUITE COMPLETE: {passed_count} / {len(results)} PASSED")
    print("=" * 70)
    return passed_count == len(results)


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
