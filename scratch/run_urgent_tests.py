import sys
import os
import time
import requests
import json
import threading
import re

BASE_URL = "http://127.0.0.1:5000"

def get_authenticated_session():
    session = requests.Session()
    get_res = session.get(f"{BASE_URL}/auth/login")
    m = re.search(r'name="csrf_token"\s+value="([^"]+)"', get_res.text)
    csrf_token = m.group(1) if m else ""
    login_res = session.post(
        f"{BASE_URL}/auth/login",
        data={"identity": "alice@example.com", "password": "password123", "csrf_token": csrf_token},
        allow_redirects=True
    )
    if login_res.status_code != 200:
        raise RuntimeError(f"Login failed with status {login_res.status_code}")
    return session

def test_main_required_program(session):
    print("\n==================================================")
    print("TEST: Exact Required Python Test Program (10 lines)")
    print("==================================================")
    code = """print("TERMINAL TEST STARTED")
for i in range(1, 11):
    print("OUTPUT LINE", i)
print("TERMINAL TEST COMPLETED")
"""
    res = session.post(f"{BASE_URL}/api/terminal/start", json={"code": code, "language": "Python"})
    data = res.json()
    assert data.get("success"), f"Start failed: {data}"
    exec_id = data["execution_id"]

    output_text = ""
    exit_code = None
    for _ in range(15):
        time.sleep(0.2)
        out_res = session.get(f"{BASE_URL}/api/terminal/output?execution_id={exec_id}&offset=0")
        out_data = out_res.json()
        if out_data.get("success"):
            output_text = out_data.get("output", "")
            if not out_data.get("is_running"):
                exit_code = out_data.get("exit_code")
                break

    print("Actual Terminal Output:\n", output_text)
    assert "TERMINAL TEST STARTED" in output_text, "Missing 'TERMINAL TEST STARTED'"
    for i in range(1, 11):
        assert f"OUTPUT LINE {i}" in output_text, f"Missing 'OUTPUT LINE {i}'"
    assert "TERMINAL TEST COMPLETED" in output_text, "Missing 'TERMINAL TEST COMPLETED'"
    assert exit_code == 0, f"Expected exit 0, got {exit_code}"
    print("✓ MAIN REQUIRED PROGRAM PASSED!")
    return True

def test_1_compilation_error(session):
    print("\n==================================================")
    print("TEST 1: Compilation Error Program")
    print("==================================================")
    c_err_code = """#include <stdio.h>
int main() {
    printf("Syntax Error Here")
    return 0;
}
"""
    res = session.post(f"{BASE_URL}/api/terminal/start", json={"code": c_err_code, "language": "C"})
    data = res.json()
    print("Start response:", data)
    assert data.get("success"), f"Expected success=True, got {data}"
    assert data.get("is_running") is False, "Expected is_running=False on compilation error"

    exec_id = data["execution_id"]
    out_res = session.get(f"{BASE_URL}/api/terminal/output?execution_id={exec_id}&offset=0")
    out_data = out_res.json()
    comp_out = out_data.get("compilation_output", "")
    exit_code = out_data.get("exit_code")

    print("Compilation Output:\n", comp_out)
    assert "error:" in comp_out or "error:" in out_data.get("output", ""), "Missing compiler error"
    assert exit_code != 0, "Expected non-zero exit code"
    print("✓ TEST 1 COMPILATION ERROR PASSED!")
    return True

def test_2_runtime_error(session):
    print("\n==================================================")
    print("TEST 2: Runtime Error Program")
    print("==================================================")
    py_runtime_err = """def divide(a, b):
    return a / b

print("Starting calculation...")
result = divide(10, 0)
print("Result:", result)
"""
    res = session.post(f"{BASE_URL}/api/terminal/start", json={"code": py_runtime_err, "language": "Python"})
    data = res.json()
    exec_id = data["execution_id"]

    output_text = ""
    exit_code = None
    runtime_err = ""
    for _ in range(15):
        time.sleep(0.2)
        out_res = session.get(f"{BASE_URL}/api/terminal/output?execution_id={exec_id}&offset=0")
        out_data = out_res.json()
        if out_data.get("success"):
            output_text = out_data.get("output", "")
            runtime_err = out_data.get("runtime_errors", "")
            if not out_data.get("is_running"):
                exit_code = out_data.get("exit_code")
                break

    print("Output text:\n", output_text)
    print("Runtime errors:\n", runtime_err)
    assert "ZeroDivisionError" in output_text or "ZeroDivisionError" in runtime_err, "Missing ZeroDivisionError"
    assert exit_code != 0, f"Expected non-zero exit code, got {exit_code}"
    print("✓ TEST 2 RUNTIME ERROR PASSED!")
    return True

def test_3_input_accepting_program(session):
    print("\n==================================================")
    print("TEST 3: Program That Accepts Input")
    print("==================================================")
    code = """name = input("Enter your name: ")
age = int(input("Enter your age: "))
print("Hello", name)
print("Your age is", age)
"""
    res = session.post(f"{BASE_URL}/api/terminal/start", json={"code": code, "language": "Python"})
    data = res.json()
    exec_id = data["execution_id"]

    time.sleep(0.5)
    session.post(f"{BASE_URL}/api/terminal/input", json={"execution_id": exec_id, "input": "Prabhugouda"})
    time.sleep(0.5)
    session.post(f"{BASE_URL}/api/terminal/input", json={"execution_id": exec_id, "input": "21"})

    output_text = ""
    exit_code = None
    for _ in range(15):
        time.sleep(0.2)
        out_res = session.get(f"{BASE_URL}/api/terminal/output?execution_id={exec_id}&offset=0")
        out_data = out_res.json()
        if out_data.get("success") and not out_data.get("is_running"):
            output_text = out_data.get("output", "")
            exit_code = out_data.get("exit_code")
            break

    print("Output:\n", output_text)
    assert "Hello Prabhugouda" in output_text, "Missing 'Hello Prabhugouda'"
    assert "Your age is 21" in output_text, "Missing 'Your age is 21'"
    assert exit_code == 0, f"Expected exit 0, got {exit_code}"
    print("✓ TEST 3 INPUT ACCEPTING PROGRAM PASSED!")
    return True

def test_4_parallel_analysis_and_execution(session):
    print("\n==================================================")
    print("TEST 4: Code Analysis & Run Code Simultaneously")
    print("==================================================")
    code = """def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)

for i in range(1, 10):
    print(f"Fib({i}) = {fibonacci(i)}")
"""
    results = {}

    def run_analysis():
        t0 = time.time()
        res = session.post(f"{BASE_URL}/api/review/", json={"code": code, "language": "Python"})
        results["analysis"] = {"status": res.status_code, "data": res.json(), "duration": round((time.time() - t0)*1000)}

    def run_execution():
        t0 = time.time()
        res = session.post(f"{BASE_URL}/api/terminal/start", json={"code": code, "language": "Python"})
        start_data = res.json()
        exec_id = start_data["execution_id"]
        output_text = ""
        for _ in range(20):
            time.sleep(0.2)
            out_res = session.get(f"{BASE_URL}/api/terminal/output?execution_id={exec_id}&offset=0")
            out_data = out_res.json()
            if out_data.get("success") and not out_data.get("is_running"):
                output_text = out_data.get("output", "")
                break
        results["execution"] = {"status": res.status_code, "output": output_text, "duration": round((time.time() - t0)*1000)}

    t_ana = threading.Thread(target=run_analysis)
    t_exe = threading.Thread(target=run_execution)

    t_ana.start()
    t_exe.start()

    t_ana.join(timeout=30)
    t_exe.join(timeout=30)

    ana = results.get("analysis", {})
    exe = results.get("execution", {})
    print(f"Parallel Analysis: status={ana.get('status')} duration={ana.get('duration')}ms")
    print(f"Parallel Execution: status={exe.get('status')} duration={exe.get('duration')}ms")
    assert ana.get("status") == 200 and ana["data"].get("success"), f"Analysis failed: {ana}"
    assert exe.get("status") == 200 and "Fib(9) = 34" in exe.get("output", ""), f"Execution failed: {exe}"
    print("✓ TEST 4 PARALLEL SIMULTANEOUS EXECUTION PASSED!")
    return True

def test_5_500_line_output(session):
    print("\n==================================================")
    print("TEST 5: 500-Line Output Program")
    print("==================================================")
    code = """for i in range(1, 501):
    print(f"Data stream line {i:03d} validated successfully")
"""
    res = session.post(f"{BASE_URL}/api/terminal/start", json={"code": code, "language": "Python"})
    data = res.json()
    exec_id = data["execution_id"]

    output_text = ""
    exit_code = None
    for _ in range(25):
        time.sleep(0.3)
        out_res = session.get(f"{BASE_URL}/api/terminal/output?execution_id={exec_id}&offset=0")
        out_data = out_res.json()
        if out_data.get("success") and not out_data.get("is_running"):
            output_text = out_data.get("output", "")
            exit_code = out_data.get("exit_code")
            break

    lines = [l for l in output_text.splitlines() if "validated successfully" in l]
    print(f"Captured {len(lines)} lines. First: '{lines[0]}', Last: '{lines[-1]}'")
    assert len(lines) == 500, f"Expected 500 lines, got {len(lines)}"
    assert exit_code == 0, f"Expected exit 0, got {exit_code}"
    print("✓ TEST 5 500-LINE OUTPUT PASSED!")
    return True

if __name__ == "__main__":
    s = get_authenticated_session()
    print("Authenticated session active.")
    test_main_required_program(s)
    test_1_compilation_error(s)
    test_2_runtime_error(s)
    test_3_input_accepting_program(s)
    test_4_parallel_analysis_and_execution(s)
    test_5_500_line_output(s)
    print("\n================================================================")
    print("🎉 ALL 6 STAGE 7 REQUIRED PROOF TESTS PASSED CONCURRENTLY! 🎉")
    print("================================================================")
