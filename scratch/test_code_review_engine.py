"""
scratch/test_code_review_engine.py
Automated end-to-end verification of Language Detection, Static Analysis,
100-Point Scoring Rubric, 6-Section Report, and Flask API endpoints.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__) + "/.."))
import json
from app import create_app
from extensions import db
from app.models import User
from app.services.language_detector import LanguageDetector
from app.services.code_analyzer import CodeAnalyzer


def test_language_detection():
    print("\n--- 1. Testing Language Detector ---")
    test_cases = [
        (
            "#include <stdio.h>\nint main() {\n    printf(\"Hello, World!\\n\");\n    return 0;\n}",
            "main.c",
            "C"
        ),
        (
            "#include <iostream>\nusing namespace std;\nint main() {\n    cout << \"Hello C++\" << endl;\n    return 0;\n}",
            "app.cpp",
            "C++"
        ),
        (
            "def calculate_sum(a, b):\n    return a + b\n\nif __name__ == '__main__':\n    print(calculate_sum(10, 20))",
            "calc.py",
            "Python"
        ),
        (
            "public class Calculator {\n    public static void main(String[] args) {\n        System.out.println(\"Hello Java\");\n    }\n}",
            "Calculator.java",
            "Java"
        ),
        (
            "const sum = (a, b) => a + b;\nconsole.log(sum(5, 10));\nmodule.exports = sum;",
            "index.js",
            "JavaScript"
        ),
        (
            "<?php\n$name = 'World';\necho 'Hello ' . $name;\n?>",
            "index.php",
            "PHP"
        ),
    ]

    for code, filename, expected in test_cases:
        det_lang, conf, reason = LanguageDetector.detect_language(code=code, filename=filename)
        assert det_lang == expected, f"Expected {expected}, got {det_lang} ({reason})"
        print(f"  [PASS] {filename} -> Detected {det_lang} (confidence: {conf:.2f})")

    # Test Mismatch Warning: C code with Python selected
    c_code = "#include <stdio.h>\nint main() { printf(\"Test\"); return 0; }"
    is_match, detected, warning = LanguageDetector.validate_language(c_code, "Python")
    assert not is_match, "Should flag mismatch for C code when Python is selected"
    assert detected == "C", f"Expected detected 'C', got {detected}"
    assert warning is not None, "Warning message must not be None"
    print(f"  [PASS] Mismatch detection verified: '{warning}'")


def test_code_analyzer_and_rubric():
    print("\n--- 2. Testing Code Analyzer & 100-Point Rubric ---")

    # 1. Python code with critical syntax error and insecure eval
    broken_python = (
        "def broken_function(x)\n" # missing colon
        "    y = eval(x)\n"
        "    return y\n"
    )
    result_py = CodeAnalyzer.analyze_code(broken_python, "Python")
    score_py = result_py["overall_score"]
    grade_py = result_py["grade"]
    print(f"  Broken Python analysis: Score={score_py}/100, Grade={grade_py}")
    assert score_py < 60, f"Expected low score for syntax error, got {score_py}"
    assert grade_py in ("F", "D"), f"Expected failing grade, got {grade_py}"
    assert result_py["categories"]["Correctness and logic"]["marks_awarded"] == 0, "Correctness must be 0 for syntax error"
    print("  [PASS] Python syntax error correctly nullified correctness marks")

    # 2. C code with buffer overflow risk (gets)
    c_vuln_code = (
        "#include <stdio.h>\n"
        "int main() {\n"
        "    char buffer[16];\n"
        "    gets(buffer);\n"
        "    printf(\"%s\\n\", buffer);\n"
        "    return 0;\n"
        "}\n"
    )
    result_c = CodeAnalyzer.analyze_code(c_vuln_code, "C")
    score_c = result_c["overall_score"]
    sec_marks = result_c["categories"]["Security"]["marks_awarded"]
    sec_deductions = result_c["categories"]["Security"]["deductions"]
    print(f"  Vulnerable C analysis: Score={score_c}/100, Security={sec_marks}/20, Deductions={len(sec_deductions)}")
    assert sec_marks < 20, "Security marks should be deducted for gets() call"
    assert any("gets" in d["reason"].lower() or "gets" in d.get("title", "").lower() for d in sec_deductions), "Deduction for gets() expected"
    print("  [PASS] C buffer overflow vulnerability correctly deducted points")

    # 3. Clean Python code
    clean_python = (
        "\"\"\"A clean math utility module.\"\"\"\n\n"
        "def compute_average(numbers: list[float]) -> float:\n"
        "    \"\"\"Compute the arithmetic mean of a list of numbers.\"\"\"\n"
        "    if not numbers:\n"
        "        raise ValueError(\"List cannot be empty\")\n"
        "    return sum(numbers) / len(numbers)\n"
    )
    result_clean = CodeAnalyzer.analyze_code(clean_python, "Python")
    score_clean = result_clean["overall_score"]
    grade_clean = result_clean["grade"]
    print(f"  Clean Python analysis: Score={score_clean}/100, Grade={grade_clean}")
    assert score_clean >= 90, f"Clean code should score >= 90, got {score_clean}"
    assert grade_clean in ("A+", "A"), f"Clean code should get A/A+, got {grade_clean}"
    print("  [PASS] Clean Python code scored high with proper grade")


def test_flask_endpoints():
    print("\n--- 3. Testing Flask API Endpoints ---")
    app = create_app()
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False

    with app.app_context():
        # Ensure a test user exists
        test_user = User.query.filter_by(username="eng_tester").first()
        if not test_user:
            test_user = User(username="eng_tester", email="eng_tester@example.com")
            test_user.set_password("SecurePass123!")
            db.session.add(test_user)
            db.session.commit()

        client = app.test_client()

        # 1. Test /health and /api/health
        res_h1 = client.get("/health")
        res_h2 = client.get("/api/health")
        assert res_h1.status_code == 200, f"/health failed: {res_h1.status_code}"
        assert res_h2.status_code == 200, f"/api/health failed: {res_h2.status_code}"
        print("  [PASS] /health and /api/health returned 200 OK")

        # 2. Test /api/detect-language
        res_det = client.post("/api/detect-language", json={
            "code": "#include <stdio.h>\nint main() { printf(\"hi\"); return 0; }",
            "filename": "program.c"
        })
        assert res_det.status_code == 200, f"/api/detect-language failed: {res_det.status_code}"
        det_data = res_det.get_json()
        assert det_data["detected_language"] == "C"
        print("  [PASS] /api/detect-language successfully identified C")

        # 3. Log in test user for review tests
        with client.session_transaction() as sess:
            sess["_user_id"] = str(test_user.id)
            sess["_fresh"] = True

        # 4. Test /api/review/ with C code (and selected language as Python to test mismatch alert)
        c_code_sample = (
            "#include <stdio.h>\n"
            "#include <stdlib.h>\n\n"
            "int main() {\n"
            "    char *buffer = (char *)malloc(64);\n"
            "    gets(buffer);\n"
            "    printf(\"%s\\n\", buffer);\n"
            "    return 0;\n"
            "}\n"
        )
        res_rev = client.post("/api/review/", json={
            "code": c_code_sample,
            "language": "Python"
        })
        assert res_rev.status_code == 200, f"/api/review/ failed: {res_rev.status_code}, {res_rev.get_data(as_text=True)}"
        rev_data = res_rev.get_json()
        assert rev_data["success"] is True
        result = rev_data["result"]

        # Validate structured 6-section response & 100-point rubric
        assert "overall_score" in result, "Missing overall_score"
        assert "grade" in result, "Missing grade"
        assert "rubric_breakdown" in result, "Missing rubric_breakdown"
        assert "errors_found" in result, "Missing errors_found"
        assert "code_quality_feedback" in result, "Missing code_quality_feedback"
        assert "security_analysis" in result, "Missing security_analysis"
        assert "performance_analysis" in result, "Missing performance_analysis"
        assert "corrected_code" in result, "Missing corrected_code"
        assert "final_feedback" in result, "Missing final_feedback"

        # Validate mismatch notice
        assert result.get("language_match") is False, "Expected language_match to be False"
        assert "mismatch_warning" in result and result["mismatch_warning"] is not None
        print(f"  [PASS] /api/review/ returned complete 6-section report for C code (Score: {result['overall_score']}/100, Grade: {result['grade']})")
        print(f"         Mismatch warning: {result['mismatch_warning']}")

        # 5. Test empty code rejection
        res_empty = client.post("/api/review/", json={"code": "", "language": "Python"})
        assert res_empty.status_code == 400, "Empty code should return 400"
        print("  [PASS] /api/review/ empty code properly rejected with 400")

        # 6. Test /api/chat when GEMINI_API_KEY is empty
        res_chat = client.post("/api/chat", json={"message": "Hello"})
        # Should return 503 with clear instructions
        assert res_chat.status_code == 503, f"Expected 503 for missing API key, got {res_chat.status_code}"
        chat_data = res_chat.get_json()
        assert "GEMINI_API_KEY" in chat_data.get("instructions", "") or "GEMINI_API_KEY" in chat_data.get("error", "")
        print("  [PASS] /api/chat gracefully handles unconfigured key with 503 and clear setup instructions")


if __name__ == "__main__":
    try:
        test_language_detection()
        test_code_analyzer_and_rubric()
        test_flask_endpoints()
        print("\n==========================================")
        print("  ALL TESTS PASSED SUCCESSFULLY! (100%)   ")
        print("==========================================\n")
    except AssertionError as e:
        print(f"\n[FAIL] Assertion failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
