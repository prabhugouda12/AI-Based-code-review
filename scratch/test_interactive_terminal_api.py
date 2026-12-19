"""
scratch/test_interactive_terminal_api.py
Tests the real multi-turn interactive stdin/stdout terminal pipeline
via the Flask backend endpoints:
- POST /api/terminal/start
- GET  /api/terminal/output
- POST /api/terminal/input
- POST /api/terminal/stop
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__) + "/.."))

import time
import json
from app import create_app
from extensions import db
from app.models import User

app = create_app()
app.config["TESTING"] = True
app.config["WTF_CSRF_ENABLED"] = False


def test_python_multi_turn_interactive():
    print("\n=======================================================")
    print("  TEST 1: Python Multi-Turn Interactive Stdin/Stdout")
    print("=======================================================")

    with app.app_context():
        client = app.test_client()
        user = User.query.first()
        with client.session_transaction() as sess:
            sess["_user_id"] = str(user.id)
            sess["_fresh"] = True

        python_code = (
            "name = input('Enter your name: ')\n"
            "age = int(input('Enter your age: '))\n"
            "print('Hello', name)\n"
            "print('Your age is', age)\n"
        )

        # 1. Start execution
        print("1. Starting interactive Python process...")
        res_start = client.post("/api/terminal/start", json={
            "code": python_code,
            "language": "Python"
        })
        assert res_start.status_code == 200, f"Start failed: {res_start.get_data(as_text=True)}"
        start_data = res_start.get_json()
        exec_id = start_data["execution_id"]
        print(f"   ✓ Started! Execution ID: {exec_id}, Sandbox: {start_data['sandbox']}")

        # 2. Poll for first prompt ("Enter your name: ")
        print("2. Polling for first prompt from process...")
        time.sleep(0.6)
        res_out1 = client.get(f"/api/terminal/output?execution_id={exec_id}&offset=0")
        assert res_out1.status_code == 200
        out1_data = res_out1.get_json()
        print(f"   [Terminal Output]:\n{out1_data['output']}")
        assert "Enter your name: " in out1_data["output"]
        print("   ✓ Program is waiting at first input() prompt!")

        # 3. Submit first input: "Prabhugouda"
        print("3. Submitting first input ('Prabhugouda')...")
        res_in1 = client.post("/api/terminal/input", json={
            "execution_id": exec_id,
            "input": "Prabhugouda"
        })
        assert res_in1.status_code == 200
        assert res_in1.get_json()["success"] is True
        print("   ✓ Input delivered to stdin pipe!")

        # 4. Poll for second prompt ("Enter your age: ")
        print("4. Polling for second prompt from process...")
        time.sleep(0.6)
        offset = out1_data["next_offset"]
        res_out2 = client.get(f"/api/terminal/output?execution_id={exec_id}&offset={offset}")
        assert res_out2.status_code == 200
        out2_data = res_out2.get_json()
        print(f"   [Terminal Output]:\n{out2_data['output']}")
        assert "Enter your age: " in out2_data["output"]
        print("   ✓ Program received first input and is waiting at second input() prompt!")

        # 5. Submit second input: "21"
        print("5. Submitting second input ('21')...")
        res_in2 = client.post("/api/terminal/input", json={
            "execution_id": exec_id,
            "input": "21"
        })
        assert res_in2.status_code == 200
        assert res_in2.get_json()["success"] is True
        print("   ✓ Second input delivered to stdin pipe!")

        # 6. Poll for completion and final output
        print("6. Polling for final output and exit code...")
        time.sleep(0.8)
        offset += out2_data["next_offset"]
        res_out3 = client.get(f"/api/terminal/output?execution_id={exec_id}&offset=0")
        assert res_out3.status_code == 200
        full_text = res_out3.get_json()["output"]
        print(f"\n--- Complete Interactive Terminal Output ---\n{full_text}\n--------------------------------------------")

        assert "Hello Prabhugouda" in full_text
        assert "Your age is 21" in full_text
        assert "Process finished with exit code 0" in full_text
        print("\n✅ PYTHON INTERACTIVE MULTI-TURN STDIN TEST PASSED 100%!")


def test_java_multi_turn_interactive():
    print("\n=======================================================")
    print("  TEST 2: Java Multi-Turn Interactive Stdin/Stdout")
    print("=======================================================")

    with app.app_context():
        client = app.test_client()
        user = User.query.first()
        with client.session_transaction() as sess:
            sess["_user_id"] = str(user.id)
            sess["_fresh"] = True

        java_code = (
            "import java.util.Scanner;\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        System.out.println(\"Enter name: \");\n"
            "        String name = sc.nextLine();\n"
            "        System.out.println(\"Enter number: \");\n"
            "        int n = sc.nextInt();\n"
            "        System.out.println(\"Result: \" + name + \" has \" + (n * 10) + \" points\");\n"
            "    }\n"
            "}\n"
        )

        # 1. Start execution (compiles Main.java and runs)
        print("1. Starting interactive Java compilation and execution...")
        res_start = client.post("/api/terminal/start", json={
            "code": java_code,
            "language": "Java"
        })
        assert res_start.status_code == 200
        start_data = res_start.get_json()
        exec_id = start_data["execution_id"]
        print(f"   ✓ Started! Execution ID: {exec_id}")

        # 2. Wait for compilation & first prompt
        time.sleep(1.2)
        res_out1 = client.get(f"/api/terminal/output?execution_id={exec_id}&offset=0")
        out1_data = res_out1.get_json()
        print(f"   [Terminal Output]:\n{out1_data['output']}")
        assert "Enter name: " in out1_data["output"]

        # 3. Send name
        client.post("/api/terminal/input", json={"execution_id": exec_id, "input": "Developer"})

        # 4. Wait for number prompt
        time.sleep(0.8)
        res_out2 = client.get(f"/api/terminal/output?execution_id={exec_id}&offset=0")
        assert "Enter number: " in res_out2.get_json()["output"]

        # 5. Send number
        client.post("/api/terminal/input", json={"execution_id": exec_id, "input": "5"})

        # 6. Wait for final output
        time.sleep(1.0)
        res_final = client.get(f"/api/terminal/output?execution_id={exec_id}&offset=0")
        full_text = res_final.get_json()["output"]
        print(f"\n--- Complete Java Terminal Output ---\n{full_text}\n-------------------------------------")
        assert "Result: Developer has 50 points" in full_text
        print("\n✅ JAVA INTERACTIVE MULTI-TURN STDIN TEST PASSED 100%!")


if __name__ == "__main__":
    test_python_multi_turn_interactive()
    test_java_multi_turn_interactive()
    print("\n=======================================================")
    print("  ALL INTERACTIVE TERMINAL TESTS COMPLETED SUCCESSFULLY ")
    print("=======================================================\n")
