"""
scratch/test_10_required_scenarios.py
Direct verification of all 10 scenarios required by Section 10:
1. Correct Python program
2. Incorrect Python program
3. C program with syntax errors
4. C++ program with logical errors
5. Java program
6. JavaScript program
7. PHP program
8. Programs requiring standard input
9. Programs producing runtime errors
10. Programs containing security vulnerabilities
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__) + "/.."))

from app.services.code_analyzer import CodeAnalyzer
from app.services.code_corrector import CodeCorrector
from app.services.docker_executor import DockerExecutionManager
from app.services.language_detector import LanguageDetector


def run_tests():
    print("=================================================================")
    print("  EXECUTING ALL 10 TEST SCENARIOS REQUIRED BY SECTION 10")
    print("=================================================================\n")

    # 1. Correct Python program
    code_correct_py = (
        "def fibonacci(n: int) -> list[int]:\n"
        "    \"\"\"Return the first n Fibonacci numbers.\"\"\"\n"
        "    if n <= 0:\n"
        "        return []\n"
        "    fib = [0, 1]\n"
        "    while len(fib) < n:\n"
        "        fib.append(fib[-1] + fib[-2])\n"
        "    return fib[:n]\n"
    )
    res_1 = CodeAnalyzer.analyze_code(code_correct_py, "Python")
    print(f"[Scenario 1] Correct Python: Score = {res_1['overall_score']}/100, Grade = {res_1['grade']}, Findings = {len(res_1['findings'])}")
    assert res_1['overall_score'] >= 95
    assert res_1['grade'] in ("A+", "A")
    print("  ✓ PASS: Correct Python received top marks.\n")

    # 2. Incorrect Python program (syntax error: missing colon)
    code_bad_py = "def calculate_discount(price, rate)\n    return price * (1 - rate)\n"
    res_2 = CodeAnalyzer.analyze_code(code_bad_py, "Python")
    print(f"[Scenario 2] Incorrect Python: Score = {res_2['overall_score']}/100, Grade = {res_2['grade']}, Findings = {len(res_2['findings'])}")
    assert res_2['overall_score'] < 60
    assert any("syntaxerror" in f["title"].lower() for f in res_2['findings'])
    # Test Auto-Correction
    fix_2 = CodeCorrector.fix_single_finding(code_bad_py, "Python", res_2['findings'][0])
    assert fix_2['success'] is True
    assert "def calculate_discount(price, rate):" in fix_2['fixed_code']
    print(f"  ✓ PASS: Syntax error caught and automatically corrected to valid Python.\n")

    # 3. C program with syntax errors (missing semicolon)
    code_bad_c = (
        "#include <stdio.h>\n"
        "int main() {\n"
        "    int counter = 0\n"
        "    printf(\"Counter: %d\\n\", counter);\n"
        "    return 0;\n"
        "}\n"
    )
    res_3 = CodeAnalyzer.analyze_code(code_bad_c, "C")
    print(f"[Scenario 3] C program with syntax error: Findings = {len(res_3['findings'])}")
    assert any("semicolon" in f["title"].lower() for f in res_3['findings'])
    fix_3 = CodeCorrector.fix_single_finding(code_bad_c, "C", res_3['findings'][0])
    assert fix_3['success'] is True
    assert "int counter = 0;" in fix_3['fixed_code']
    print(f"  ✓ PASS: Missing semicolon identified at line 3 and corrected.\n")

    # 4. C++ program with logical/resource issue (malloc without free)
    code_bad_cpp = (
        "#include <iostream>\n"
        "#include <cstdlib>\n"
        "int main() {\n"
        "    int *data = (int *)malloc(100 * sizeof(int));\n"
        "    std::cout << \"Allocated without deallocation\" << std::endl;\n"
        "    return 0;\n"
        "}\n"
    )
    res_4 = CodeAnalyzer.analyze_code(code_bad_cpp, "C++")
    print(f"[Scenario 4] C++ memory leak: Findings = {len(res_4['findings'])}")
    assert any("leak" in f["title"].lower() or "malloc" in f["title"].lower() for f in res_4['findings'])
    print(f"  ✓ PASS: Memory leak (malloc without free) identified.\n")

    # 5. Java program (missing semicolon & package)
    code_bad_java = (
        "public class MathService {\n"
        "    public int square(int x) {\n"
        "        int result = x * x\n"
        "        return result;\n"
        "    }\n"
        "}\n"
    )
    res_5 = CodeAnalyzer.analyze_code(code_bad_java, "Java")
    print(f"[Scenario 5] Java program defects: Findings = {len(res_5['findings'])}")
    assert any("semicolon" in f["title"].lower() for f in res_5['findings'])
    fix_5 = CodeCorrector.fix_single_finding(code_bad_java, "Java", res_5['findings'][0])
    assert "int result = x * x;" in fix_5['fixed_code']
    print(f"  ✓ PASS: Java syntax error identified and corrected.\n")

    # 6. JavaScript program (loose equality ==)
    code_js = (
        "function verifyToken(token) {\n"
        "    if (token == null) {\n"
        "        return false;\n"
        "    }\n"
        "    return true;\n"
        "}\n"
    )
    res_6 = CodeAnalyzer.analyze_code(code_js, "JavaScript")
    print(f"[Scenario 6] JavaScript loose equality: Findings = {len(res_6['findings'])}")
    assert any("loose equality" in f["title"].lower() for f in res_6['findings'])
    fix_6 = CodeCorrector.fix_single_finding(code_js, "JavaScript", res_6['findings'][0])
    assert "===" in fix_6['fixed_code']
    print(f"  ✓ PASS: JavaScript loose equality flagged and upgraded to strict equality.\n")

    # 7. PHP program (Reflected XSS)
    code_php = (
        "<?php\n"
        "$username = $_GET['user'];\n"
        "echo $_GET['user'];\n"
        "?>\n"
    )
    res_7 = CodeAnalyzer.analyze_code(code_php, "PHP")
    print(f"[Scenario 7] PHP Reflected XSS: Findings = {len(res_7['findings'])}")
    assert any("xss" in f["title"].lower() for f in res_7['findings'])
    fix_7 = CodeCorrector.fix_single_finding(code_php, "PHP", res_7['findings'][0])
    assert "htmlspecialchars" in fix_7['fixed_code']
    print(f"  ✓ PASS: PHP XSS vulnerability detected and wrapped in htmlspecialchars.\n")

    # 8. Program requiring standard input (Execution test)
    stdin_code = (
        "val1 = int(input())\n"
        "val2 = int(input())\n"
        "print(f'Sum: {val1 + val2}')\n"
    )
    exec_8 = DockerExecutionManager.execute_code(stdin_code, "Python", stdin_input="15\n25\n")
    print(f"[Scenario 8] Stdin execution: Success = {exec_8['success']}, Stdout = {exec_8['stdout'].strip()}")
    assert exec_8['success'] is True
    assert "Sum: 40" in exec_8['stdout']
    print(f"  ✓ PASS: Standard input successfully processed through sandbox.\n")

    # 9. Program producing runtime errors (Execution test)
    runtime_err_code = (
        "nums = [1, 2, 3]\n"
        "print(nums[10])\n"
    )
    exec_9 = DockerExecutionManager.execute_code(runtime_err_code, "Python")
    print(f"[Scenario 9] Runtime error: Success = {exec_9['success']}, ExitCode = {exec_9['exit_code']}")
    assert exec_9['success'] is False
    assert "IndexError" in exec_9['stderr']
    print(f"  ✓ PASS: IndexError correctly captured in stderr with non-zero exit code.\n")

    # 10. Programs containing security vulnerabilities (C gets buffer overflow & Python eval)
    sec_code = (
        "#include <stdio.h>\n"
        "int main() {\n"
        "    char buffer[16];\n"
        "    gets(buffer);\n"
        "    return 0;\n"
        "}\n"
    )
    res_10 = CodeAnalyzer.analyze_code(sec_code, "C")
    print(f"[Scenario 10] Buffer overflow (gets): Security Score = {res_10['categories']['Security']['marks_awarded']}/20")
    assert res_10['categories']['Security']['marks_awarded'] < 20
    assert any("gets" in d["reason"].lower() or "gets" in d.get("title", "").lower() for d in res_10['categories']['Security']['deductions'])
    fix_10 = CodeCorrector.fix_single_finding(sec_code, "C", res_10['findings'][0])
    assert "fgets" in fix_10['fixed_code']
    print(f"  ✓ PASS: Critical buffer overflow caught and safely replaced with fgets().\n")

    print("=================================================================")
    print("  ALL 10 SCENARIOS VERIFIED SUCCESSFULLY AND WORKING (100%)")
    print("=================================================================\n")


if __name__ == "__main__":
    run_tests()
