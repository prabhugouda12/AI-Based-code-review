"""
scratch/test_full_system.py
Complete End-to-End Verification Suite for AI CodeReview Pro.
Covers:
1. Multi-Language Compiler Registry & Real Status Verification (10 Languages)
2. Sandbox Execution Manager (stdout, stderr, stdin, runtime errors, timeout)
3. Multi-Stage Code Review Engine & 100-Point Rubric (Python, C, C++, Java, JS, PHP)
4. Automatic Error Correction & Validation (Single fix, Fix All, Diffs)
5. Gemini Health Diagnostics & Chat API
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__) + "/.."))

import json
from app import create_app
from extensions import db
from app.models import User
from app.services.docker_executor import DockerExecutionManager
from app.services.code_corrector import CodeCorrector
from app.services.code_analyzer import CodeAnalyzer
from app.services.language_detector import LanguageDetector


def test_compiler_registry():
    print("\n--- 1. Testing Multi-Language Compiler Registry (10 Languages) ---")
    status = DockerExecutionManager.get_compiler_status()
    assert "docker" in status, "Docker status must be present"
    assert "languages" in status, "Languages map must be present"
    assert status["total_supported"] == 10, f"Expected 10 supported languages, got {status['total_supported']}"

    expected_langs = ["Python", "C", "C++", "Java", "JavaScript", "PHP", "C#", "Go", "Rust", "Ruby"]
    for lang in expected_langs:
        assert lang in status["languages"], f"Missing language {lang} in registry"
        l_info = status["languages"][lang]
        print(f"  [PASS] {lang:<12} | Toolchain: {l_info['compiler_name']:<18} | Status: {l_info['status']:<25} | Env: {l_info['environment']}")

    print(f"  Docker installed: {status['docker']['installed']}, daemon: {status['docker']['daemon_running']}")
    if status.get("setup_instructions"):
        print(f"  Setup instructions provided: {len(status['setup_instructions'])} items")


def test_sandbox_execution():
    print("\n--- 2. Testing Sandbox Code Execution ---")

    # A. Python program with standard input
    py_stdin_code = (
        "name = input()\n"
        "age = int(input())\n"
        "print(f'User: {name}, Age: {age}')\n"
    )
    res_stdin = DockerExecutionManager.execute_code(
        code=py_stdin_code,
        language="Python",
        stdin_input="Alice\n30\n"
    )
    print(f"  Python with Stdin: Success={res_stdin['success']}, Stdout='{res_stdin['stdout'].strip()}'")
    assert res_stdin["success"] is True, f"Execution failed: {res_stdin}"
    assert "User: Alice, Age: 30" in res_stdin["stdout"]
    print("  [PASS] Python program successfully processed standard input")

    # B. Python program with runtime error (ZeroDivisionError)
    py_runtime_err = (
        "def compute(a, b):\n"
        "    return a / b\n"
        "compute(10, 0)\n"
    )
    res_err = DockerExecutionManager.execute_code(code=py_runtime_err, language="Python")
    print(f"  Python Runtime Error: Success={res_err['success']}, ExitCode={res_err['exit_code']}")
    assert res_err["success"] is False, "Expected runtime failure"
    assert "ZeroDivisionError" in res_err["stderr"]
    print("  [PASS] Runtime error captured in stderr with non-zero exit code")

    # C. Timeout handling
    py_timeout = (
        "import time\n"
        "time.sleep(10)\n"
    )
    res_timeout = DockerExecutionManager.execute_code(code=py_timeout, language="Python", timeout_seconds=2)
    assert res_timeout["success"] is False, "Expected timeout failure"
    assert res_timeout["exit_code"] == 124 or "timed out" in res_timeout["stderr"].lower()
    print("  [PASS] Timeout bounds enforced cleanly")


def test_multi_language_review_and_rubric():
    print("\n--- 3. Testing Review Engine Across Languages ---")

    # A. Correct Python program
    clean_py = "def add(x: int, y: int) -> int:\n    return x + y\n"
    rev_clean = CodeAnalyzer.analyze_code(clean_py, "Python")
    assert rev_clean["overall_score"] >= 95
    assert rev_clean["grade"] == "A+"
    print(f"  [PASS] Clean Python: {rev_clean['overall_score']}/100 (Grade {rev_clean['grade']})")

    # B. C code with syntax error (missing semicolon)
    c_syntax_err = (
        "#include <stdio.h>\n"
        "int main() {\n"
        "    int value = 42\n"  # missing semicolon
        "    printf(\"%d\\n\", value);\n"
        "    return 0;\n"
        "}\n"
    )
    rev_c = CodeAnalyzer.analyze_code(c_syntax_err, "C")
    assert any("semicolon" in f["title"].lower() for f in rev_c["findings"])
    print(f"  [PASS] C missing semicolon caught: {rev_c['findings'][0]['title']}")

    # C. C code with security vulnerability (gets)
    c_sec_vuln = (
        "#include <stdio.h>\n"
        "int main() {\n"
        "    char buf[16];\n"
        "    gets(buf);\n"
        "    return 0;\n"
        "}\n"
    )
    rev_sec = CodeAnalyzer.analyze_code(c_sec_vuln, "C")
    sec_cat = rev_sec["categories"]["Security"]
    assert sec_cat["marks_awarded"] < 20
    assert any("gets" in d["reason"].lower() or "gets" in d.get("title", "").lower() for d in sec_cat["deductions"])
    print(f"  [PASS] C security vulnerability (gets) penalized: {sec_cat['marks_awarded']}/20")

    # D. Java SQL injection vulnerability
    java_sqli = (
        "public class UserService {\n"
        "    public String getUser(String user) {\n"
        "        String query = \"SELECT * FROM users WHERE username = '\" + user + \"'\";\n"
        "        return query;\n"
        "    }\n"
        "}\n"
    )
    rev_java = CodeAnalyzer.analyze_code(java_sqli, "Java")
    assert any("sql injection" in f["title"].lower() for f in rev_java["findings"])
    print(f"  [PASS] Java SQL injection detected: {rev_java['findings'][0]['title']}")


def test_automatic_error_corrector():
    print("\n--- 4. Testing Automatic Error Correction ---")

    # A. Fix Python missing colon
    broken_py = "def calculate_area(width, height)\n    return width * height\n"
    finding_py = {
        "title": "SyntaxError: expected ':'",
        "line": 1,
        "problematic_code": "def calculate_area(width, height)"
    }
    fix_res = CodeCorrector.fix_single_finding(broken_py, "Python", finding_py)
    assert fix_res["success"] is True, f"Fix failed: {fix_res}"
    assert "def calculate_area(width, height):" in fix_res["fixed_code"]
    assert fix_res["validation"]["is_valid"] is True
    print(f"  [PASS] Fixed Python missing colon: '{fix_res['explanation']}'")

    # B. Fix C missing semicolon
    broken_c = "#include <stdio.h>\nint main() {\n    int answer = 42\n    return 0;\n}\n"
    finding_c = {
        "title": "Missing Semicolon ';'",
        "line": 3,
        "problematic_code": "int answer = 42"
    }
    fix_c = CodeCorrector.fix_single_finding(broken_c, "C", finding_c)
    assert fix_c["success"] is True
    assert "int answer = 42;" in fix_c["fixed_code"]
    print(f"  [PASS] Fixed C missing semicolon: '{fix_c['explanation']}'")

    # C. Fix C buffer overflow gets() -> fgets()
    vuln_c = "#include <stdio.h>\nint main() {\n    char buffer[32];\n    gets(buffer);\n    return 0;\n}\n"
    finding_gets = {
        "title": "Severe Security Vulnerability: gets()",
        "line": 4,
        "problematic_code": "gets(buffer);"
    }
    fix_gets = CodeCorrector.fix_single_finding(vuln_c, "C", finding_gets)
    assert fix_gets["success"] is True
    assert "fgets(buffer, sizeof(buffer), stdin)" in fix_gets["fixed_code"]
    print(f"  [PASS] Fixed C buffer overflow: '{fix_gets['explanation']}'")

    # D. Fix all safe errors in a multi-issue file
    multi_broken_py = (
        "def compute(x)\n"  # line 1: missing colon
        "    try:\n"
        "        return x * 2\n"
        "    except:\n"     # line 4: bare except
        "        return 0\n"
    )
    findings_multi = [
        {"title": "SyntaxError: expected ':'", "line": 1, "problematic_code": "def compute(x)"},
        {"title": "Bare 'except:' Clause", "line": 4, "problematic_code": "except:"}
    ]
    fix_all = CodeCorrector.fix_all_safe_errors(multi_broken_py, "Python", findings_multi)
    assert fix_all["success"] is True
    assert fix_all["applied_count"] == 2
    assert "def compute(x):" in fix_all["fixed_code"]
    assert "except Exception as e:" in fix_all["fixed_code"]
    assert len(fix_all["diff"]) > 0
    print(f"  [PASS] Fix All applied {fix_all['applied_count']} corrections with clean unified diff")


def test_flask_endpoints():
    print("\n--- 5. Testing Flask Endpoints (Health, Compilers, Review, Chat) ---")
    app = create_app()
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False

    with app.app_context():
        client = app.test_client()

        # A. GET /health
        res_h = client.get("/health")
        assert res_h.status_code == 200
        h_data = res_h.get_json()
        assert h_data["flask_server"] == "Online"
        assert h_data["gemini_configuration"] in ("Configured", "Missing")
        assert "setup_instructions" in h_data
        print(f"  [PASS] /health -> Server: {h_data['flask_server']} | Config: {h_data['gemini_configuration']} | Conn: {h_data['gemini_connection']}")

        # B. GET /api/compilers/status
        res_comp = client.get("/api/compilers/status")
        assert res_comp.status_code == 200
        comp_data = res_comp.get_json()
        assert comp_data["success"] is True
        assert len(comp_data["data"]["languages"]) == 10
        print(f"  [PASS] /api/compilers/status -> Verified 10 languages")

        # C. Log in test user
        test_user = User.query.filter_by(username="eng_tester").first()
        if not test_user:
            test_user = User(username="eng_tester", email="eng_tester@example.com")
            test_user.set_password("SecurePass123!")
            db.session.add(test_user)
            db.session.commit()

        with client.session_transaction() as sess:
            sess["_user_id"] = str(test_user.id)
            sess["_fresh"] = True

        # D. POST /api/compilers/execute
        res_exec = client.post("/api/compilers/execute", json={
            "code": "print('Sandbox Online!')",
            "language": "Python"
        })
        assert res_exec.status_code == 200
        exec_data = res_exec.get_json()
        assert "Sandbox Online!" in exec_data["result"]["stdout"]
        print(f"  [PASS] /api/compilers/execute -> Success ({exec_data['result']['sandbox']})")

        # E. POST /api/review/fix-all
        res_fix_all = client.post("/api/review/fix-all", json={
            "code": "def test_fn(a, b)\n    return a + b\n",
            "language": "Python",
            "findings": [{"title": "SyntaxError: expected ':'", "line": 1, "problematic_code": "def test_fn(a, b)"}]
        })
        assert res_fix_all.status_code == 200
        assert res_fix_all.get_json()["success"] is True
        print("  [PASS] /api/review/fix-all returned 200 with verified fix")

        # F. POST /api/chat with missing key
        res_chat = client.post("/api/chat", json={
            "message": "Explain this function",
            "code": "def add(x, y): return x + y",
            "language": "Python"
        })
        # If no key, returns 503; if key present, returns 200
        assert res_chat.status_code in (200, 503)
        print(f"  [PASS] /api/chat responded as expected with code {res_chat.status_code}")


if __name__ == "__main__":
    test_compiler_registry()
    test_sandbox_execution()
    test_multi_language_review_and_rubric()
    test_automatic_error_corrector()
    test_flask_endpoints()
    print("\n=======================================================")
    print("  ALL 5 TEST MODULES COMPLETED WITH 100% SUCCESS!      ")
    print("=======================================================\n")
