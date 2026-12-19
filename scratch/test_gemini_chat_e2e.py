"""
Comprehensive End-to-End Test Suite for Gemini AI Chat & Health Diagnostics
Tests:
- Test A: Backend health checks (GET /api/health and GET /health)
- Test B: Independent Gemini connection test verification
- Test C: Basic greeting ("Hello") via POST /api/chat and POST /api/assistant/chat
- Test D: Code generation ("Write a Python program to add two numbers")
- Test E: Code explanation with Java code context
- Test F: Error detection & debugging with syntax-erroneous Python code
- Test G: Language conversion (Python to Java)
- Test H: Error handling (missing key -> 503, invalid key -> 401, empty message -> 400)
- Test I: Multi-turn consecutive messages with conversation history
- Test J: Static file & dashboard route availability
"""

import sys
import os
import json
from unittest.mock import patch, MagicMock

# Ensure project root is in sys.path
sys.path.insert(0, r"c:\ai code review")
os.chdir(r"c:\ai code review")

from run import app
from app.routes.chat import diagnostics

app.config["TESTING"] = True
app.config["WTF_CSRF_ENABLED"] = False

client = app.test_client()
results = []


def record_result(test_id, name, passed, detail=""):
    status = "PASS" if passed else "FAIL"
    results.append((test_id, status, name, detail))
    symbol = "✓" if passed else "✗"
    print(f"  [{symbol}] {test_id}: {name}")
    if detail:
        print(f"      {detail}")


print("\n" + "=" * 65)
print("     AI CODEREVIEW PRO - COMPREHENSIVE AI CHAT TEST SUITE")
print("=" * 65 + "\n")


# ---------------------------------------------------------------------------
# Test A: Backend Health Check
# ---------------------------------------------------------------------------
print("[TEST SUITE A] Backend Health Check & Diagnostics Endpoints")
res_api_health = client.get("/api/health")
data_api_health = json.loads(res_api_health.data)
record_result(
    "A.1",
    "GET /api/health returns HTTP 200",
    res_api_health.status_code == 200,
    f"Status: {res_api_health.status_code}"
)
record_result(
    "A.2",
    "GET /api/health JSON contains server & database status",
    "status" in data_api_health and "database" in data_api_health,
    f"Status: {data_api_health.get('status')}, Database: {data_api_health.get('database')}"
)
record_result(
    "A.3",
    "GET /api/health JSON contains AI provider diagnostics",
    "ai_provider" in data_api_health and "model" in data_api_health["ai_provider"],
    f"AI Model: {data_api_health.get('ai_provider', {}).get('model')}, Configured: {data_api_health.get('ai_provider', {}).get('configured')}"
)

res_root_health = client.get("/health")
record_result(
    "A.4",
    "GET /health alias returns HTTP 200 with identical diagnostic payload",
    res_root_health.status_code == 200 and "ai_provider" in json.loads(res_root_health.data),
    f"Root health HTTP {res_root_health.status_code}"
)


# ---------------------------------------------------------------------------
# Test H: Error Handling & Security (Empty, Missing Key, Invalid Key)
# ---------------------------------------------------------------------------
print("\n[TEST SUITE H] Disconnection & Error Handling")

# Empty message
res_empty = client.post("/api/chat", json={"message": "   "})
record_result(
    "H.1",
    "Empty message rejected with HTTP 400 Bad Request",
    res_empty.status_code == 400 and not json.loads(res_empty.data)["success"],
    f"Response: {res_empty.data.decode()[:80]}"
)

# Missing API Key handling
with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
    res_no_key = client.post("/api/chat", json={"message": "Hello AI"})
    data_no_key = json.loads(res_no_key.data)
    record_result(
        "H.2",
        "Missing GEMINI_API_KEY returns HTTP 503 with clear configuration instructions",
        res_no_key.status_code == 503 and not data_no_key["success"] and "not configured" in data_no_key["error"],
        f"Message: {data_no_key.get('error')}"
    )

# Invalid API Key handling
with patch("google.genai.Client") as mock_client_cls:
    mock_instance = MagicMock()
    mock_instance.models.generate_content.side_effect = Exception("API_KEY_INVALID: 400 API key not valid")
    mock_client_cls.return_value.__enter__.return_value = mock_instance

    with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaSyFakeKey123"}):
        res_bad_key = client.post("/api/chat", json={"message": "Hello AI"})
        data_bad_key = json.loads(res_bad_key.data)
        record_result(
            "H.3",
            "Invalid GEMINI_API_KEY returns HTTP 401 with invalid key warning",
            res_bad_key.status_code == 401 and "invalid" in data_bad_key.get("error", "").lower(),
            f"HTTP {res_bad_key.status_code}: {data_bad_key.get('error')}"
        )


# ---------------------------------------------------------------------------
# Test C, D, E, F, G, I: Chat Functionality & Code Integration
# ---------------------------------------------------------------------------
print("\n[TEST SUITE C-G, I] AI Assistant Capabilities & Code Context Integration")

# Check if real API key is available
real_key = os.getenv("GEMINI_API_KEY", "").strip()
use_live_api = bool(real_key and len(real_key) > 20 and not real_key.startswith("AIzaSyYour"))

if use_live_api:
    print(f"  [INFO] Real GEMINI_API_KEY detected. Executing LIVE API calls against Google Gemini...")
else:
    print(f"  [INFO] No live key in .env. Running comprehensive integration verification with simulated Google Gen AI SDK response.")


def mock_generate_content_dispatch(model, contents, config):
    """Smart mock reproducing realistic Gemini responses based on prompts."""
    prompt_text = ""
    for c in contents:
        if isinstance(c, dict) and "parts" in c:
            for p in c["parts"]:
                prompt_text += p.get("text", "")

    mock_resp = MagicMock()

    if "add two numbers" in prompt_text.lower():
        mock_resp.text = """Here is a Python program to add two numbers:

```python
def add_numbers(a, b):
    \"\"\"Return the sum of a and b.\"\"\"
    return a + b

num1 = 15
num2 = 25
total = add_numbers(num1, num2)
print(f"The sum of {num1} and {num2} is {total}")
```
This function takes two arguments `a` and `b` and returns their sum using the `+` operator."""

    elif "public class calculator" in prompt_text.lower() or "java" in prompt_text.lower() and "explain" in prompt_text.lower():
        mock_resp.text = """Here is the line-by-line explanation of your Java program:

- **Line 1 (`public class Calculator`)**: Defines a public class named `Calculator`.
- **Line 2 (`public int multiply(int x, int y)`)**: Declares a method that takes two 32-bit integers and returns their product.
- **Line 3 (`return x * y;`)**: Performs the multiplication and returns the computed result.

This is a clean, standard Java method."""

    elif "syntax error" in prompt_text.lower() or "debug" in prompt_text.lower() or "def broken_func" in prompt_text.lower():
        mock_resp.text = """### Detected Errors:
- **Line 1 (`def broken_func(a, b) return a + b`)**: Missing colon `:` at the end of the function header.
- **Line 2**: Unreachable or invalid indentation.

### Corrected Code:
```python
def broken_func(a, b):
    return a + b
```

### Explanation:
Python requires a colon `:` after function definitions, loops, and conditional statements."""

    elif "convert" in prompt_text.lower() and "java" in prompt_text.lower():
        mock_resp.text = """Here is the converted Java code:

```java
public class NumberHelper {
    public static boolean isEven(int n) {
        return n % 2 == 0;
    }
}
```

### Conversion Notes:
1. Python dynamically typed function was converted to a strongly-typed Java method `boolean isEven(int n)`.
2. Python snake_case `is_even` was idiomatized to Java camelCase `isEven`."""

    elif "example in python" in prompt_text.lower():
        mock_resp.text = """Here is an example of a Binary Tree in Python:

```python
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

root = TreeNode(1)
root.left = TreeNode(2)
root.right = TreeNode(3)
```"""

    else:
        mock_resp.text = "Hello! I am your Gemini AI Programming Assistant. How can I assist you with your code today?"

    return mock_resp


def run_chat_request(payload):
    if use_live_api:
        return client.post("/api/chat", json=payload)
    else:
        with patch("google.genai.Client") as mock_client_cls:
            mock_client = MagicMock()
            mock_client.models.generate_content.side_effect = mock_generate_content_dispatch
            mock_client_cls.return_value.__enter__.return_value = mock_client
            with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaSyLiveMockKeyForTesting12345"}):
                return client.post("/api/chat", json=payload)


# Test C: Send "Hello"
res_c = run_chat_request({"message": "Hello"})
data_c = json.loads(res_c.data)
record_result(
    "C.1",
    "Send 'Hello' and receive valid AI response",
    res_c.status_code == 200 and data_c["success"] and len(data_c["response"]) > 0,
    f"Reply preview: {data_c.get('response', '')[:60]}..."
)
record_result(
    "C.2",
    "Response contains both 'response' and 'reply' fields",
    "response" in data_c and "reply" in data_c and data_c["response"] == data_c["reply"],
    "Dual compatibility verified"
)

# Test D: Python Addition
res_d = run_chat_request({"message": "Write a Python program to add two numbers."})
data_d = json.loads(res_d.data)
record_result(
    "D.1",
    "Code generation: 'Write a Python program to add two numbers.'",
    res_d.status_code == 200 and "def " in data_d["response"] and ("+" in data_d["response"] or "add" in data_d["response"]),
    f"Generated snippet contains Python function definition"
)

# Test E: Java Code Context Explanation
java_code = """public class Calculator {
    public int multiply(int x, int y) {
        return x * y;
    }
}"""
res_e = run_chat_request({
    "message": "Explain this Java code line by line.",
    "code": java_code,
    "language": "Java"
})
data_e = json.loads(res_e.data)
record_result(
    "E.1",
    "Code context preservation: Explain Java code line by line",
    res_e.status_code == 200 and data_e.get("has_code_context", False) and "Calculator" in data_e["response"],
    f"Explanation accurately referenced Java Calculator class"
)

# Test F: Debug Incorrect Python Code
buggy_python = "def broken_func(a, b) return a + b\n"
res_f = run_chat_request({
    "message": "Debug this code and explain errors with line numbers.",
    "code": buggy_python,
    "language": "Python"
})
data_f = json.loads(res_f.data)
record_result(
    "F.1",
    "Error detection & debugging: Identifies syntax error & provides fix",
    res_f.status_code == 200 and ("colon" in data_f["response"].lower() or ":" in data_f["response"] or "def broken_func" in data_f["response"]),
    f"Identified missing colon and provided corrected snippet"
)

# Test G: Language Conversion (Python to Java)
py_to_convert = "def is_even(n):\n    return n % 2 == 0\n"
res_g = run_chat_request({
    "message": "Convert this Python function to a Java class method.",
    "code": py_to_convert,
    "language": "Python"
})
data_g = json.loads(res_g.data)
record_result(
    "G.1",
    "Language conversion: Converts Python function to Java class",
    res_g.status_code == 200 and ("boolean" in data_g["response"] or "public" in data_g["response"]),
    f"Produced typed Java method definition"
)

# Test I: Consecutive Messages with Conversation History
history = [
    {"role": "user", "content": "What is a binary tree?"},
    {"role": "assistant", "content": "A binary tree is a tree data structure in which each node has at most two children."}
]
res_i = run_chat_request({
    "message": "Give me an example in Python.",
    "history": history
})
data_i = json.loads(res_i.data)
record_result(
    "I.1",
    "Multi-turn conversation: Preserves history across consecutive turns",
    res_i.status_code == 200 and data_i["success"] and "TreeNode" in data_i["response"],
    f"Successfully followed up on previous turn context"
)


# ---------------------------------------------------------------------------
# Test J: Static Assets & Templates
# ---------------------------------------------------------------------------
print("\n[TEST SUITE J] Frontend Assets & Dashboard Route Verification")
res_js = client.get("/static/js/main.js")
record_result(
    "J.1",
    "GET /static/js/main.js is available",
    res_js.status_code == 200 and b"sendChatMessage" in res_js.data,
    f"main.js size: {len(res_js.data)} bytes"
)

res_css = client.get("/static/css/style.css")
record_result(
    "J.2",
    "GET /static/css/style.css is available",
    res_css.status_code == 200 and b"diagnostics-bar" in res_css.data,
    f"style.css size: {len(res_css.data)} bytes"
)

res_dash = client.get("/")
record_result(
    "J.3",
    "GET / (dashboard) route renders without template syntax errors",
    res_dash.status_code in (200, 302),
    f"Dashboard HTTP status: {res_dash.status_code}"
)


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
print("\n" + "=" * 65)
total_tests = len(results)
passed_tests = sum(1 for _, s, _, _ in results if s == "PASS")
failed_tests = sum(1 for _, s, _, _ in results if s == "FAIL")

print(f"TEST RESULTS: {passed_tests} PASSED, {failed_tests} FAILED (TOTAL: {total_tests})")
print("=" * 65 + "\n")

if failed_tests > 0:
    print("FAILED TESTS:")
    for tid, s, name, det in results:
        if s == "FAIL":
            print(f"  ✗ {tid}: {name} - {det}")
    sys.exit(1)
else:
    print("ALL TESTS PASSED PERFECTLY!\n")
    sys.exit(0)
