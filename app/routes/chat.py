"""
app/routes/chat.py
Production-grade Gemini AI Chat and Diagnostics Blueprint.
Implements:
- POST /api/chat
- POST /api/assistant/chat (backward-compatible alias)
- GET  /api/health
- POST /api/chat/test (direct test connection)
- POST /api/chat/configure-key (optional backend configuration)
"""

import os
import time
import logging
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required
from google import genai
from google.genai import types

from extensions import db

chat_bp = Blueprint("chat", __name__, url_prefix="/api")
logger = logging.getLogger("ai_chat")

# Supported models in priority order
DEFAULT_MODEL = "gemini-3.1-flash-lite"
FALLBACK_MODELS = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-3.5-flash"]

SYSTEM_INSTRUCTION = """
You are an expert AI programming assistant and code review specialist in the "AI CodeReview Pro" platform.

Core Capabilities:
1. Programming Q&A: Answer all computer science and software development questions with precision.
2. Multilingual Support: Expert in Python, Java, C, C++, C#, JavaScript, TypeScript, Go, Rust, PHP, Ruby, Swift, SQL, Bash, and others.
3. Code Explanation: Explain code line-by-line, highlighting architecture, algorithmic complexity (Big-O), design patterns, and edge cases.
4. Error Detection & Debugging: Accurately locate syntax errors, logic flaws, runtime exceptions, type errors, and memory/resource leaks. When code is provided, always reference line numbers where errors exist.
5. Code Correction: Provide complete, runnable corrected code blocks along with concise explanations of what was fixed and why.
6. Language Conversion: Convert code faithfully between languages, adapting idiomatic patterns (e.g., Python list comprehensions to Java Streams).
7. Security & Optimization: Identify OWASP Top 10 vulnerabilities (SQLi, XSS, insecure deserialization, hardcoded credentials) and propose performance optimizations.
8. Interview Prep & Algorithms: Explain data structures, algorithms, system design, and coding interview solutions.

Guidelines:
- When source code is provided in the context, ground your answers in that specific code.
- Always provide clean, properly formatted markdown with language identifiers in code blocks.
- Be concise, direct, helpful, and technically rigorous.
"""

MAX_MESSAGE_LENGTH = 10_000
MAX_CODE_LENGTH = 50_000
MAX_HISTORY_ITEMS = 20

# Real-time diagnostics tracker
diagnostics = {
    "total_requests": 0,
    "total_success": 0,
    "total_errors": 0,
    "last_success_time": None,
    "last_error_time": None,
    "last_error_message": None,
    "last_latency_ms": None,
}


def get_gemini_config():
    """Retrieve current Gemini API configuration from environment with auto-reload from .env."""
    key = os.getenv("GEMINI_API_KEY", "").strip().strip("'\"")
    if not key:
        env_path = Path(__file__).resolve().parent.parent.parent / ".env"
        if env_path.exists():
            load_dotenv(env_path, override=True)
            key = os.getenv("GEMINI_API_KEY", "").strip().strip("'\"")

    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip()
    if not model or model.lower() in ("gemini-3.8-flash", "gemini-3.8", "default"):
        model = DEFAULT_MODEL
    return key, model


def clean_history(history):
    """Normalize and sanitize conversation history for the Gemini API."""
    if not isinstance(history, list):
        return []

    cleaned = []
    for item in history[-MAX_HISTORY_ITEMS:]:
        if not isinstance(item, dict):
            continue

        raw_role = str(item.get("role", "")).lower()
        content = item.get("content", "")

        if not isinstance(content, str) or not content.strip():
            continue

        # Map assistant -> model for Gemini SDK
        role = "model" if raw_role in ("assistant", "model", "ai") else "user"

        cleaned.append({
            "role": role,
            "parts": [{"text": content.strip()[:MAX_MESSAGE_LENGTH]}]
        })

    # Gemini multi-turn requirements:
    # 1. First turn must be from 'user'.
    while cleaned and cleaned[0]["role"] != "user":
        cleaned.pop(0)

    # 2. Merge consecutive turns from the same role.
    merged = []
    for turn in cleaned:
        if merged and merged[-1]["role"] == turn["role"]:
            merged[-1]["parts"][0]["text"] += "\n\n" + turn["parts"][0]["text"]
        else:
            merged.append(turn)

    return merged


def execute_gemini_chat(message: str, code: str = "", language: str = "Unknown", history: list = None):
    """
    Execute a Gemini chat request via the official google-genai SDK.
    Returns (response_text, latency_ms, None) on success, or (None, latency_ms, (status_code, error_dict)) on error.
    """
    global diagnostics
    diagnostics["total_requests"] += 1
    start_time = time.time()

    api_key, model_name = get_gemini_config()

    if not api_key:
        err_msg = (
            "Gemini API key is not configured on the server. "
            "Please add GEMINI_API_KEY to your .env file in the project root."
        )
        diagnostics["total_errors"] += 1
        diagnostics["last_error_time"] = datetime.now(timezone.utc).isoformat()
        diagnostics["last_error_message"] = "GEMINI_API_KEY is missing or empty"
        return None, 0, (503, {
            "success": False,
            "error": err_msg,
            "code": "API_KEY_MISSING",
            "diagnostics": {
                "key_configured": False,
                "model": model_name
            }
        })

    # Prepare user prompt with numbered code context if supplied
    prompt_sections = []
    if code and code.strip():
        lang_label = language.strip() if language else "Unknown"
        normalized_code = code.replace("\r\n", "\n").rstrip()
        lines_numbered = "\n".join(f"{i+1:3d} | {l}" for i, l in enumerate(normalized_code.splitlines()))
        prompt_sections.append(
            f"=== CONTEXT: USER ACTIVE SOURCE CODE ({lang_label}) ===\n"
            f"Numbered source code for exact line referencing:\n"
            f"```{lang_label.lower()}\n"
            f"{lines_numbered}\n"
            f"```\n"
            f"Raw code snippet:\n"
            f"```{lang_label.lower()}\n"
            f"{normalized_code}\n"
            f"```\n"
            f"Instructions:\n"
            f"- Ground your response, explanation, or debugging in this specific source code.\n"
            f"- When referencing issues, bugs, or logic, always refer to the exact line number from the numbered snippet.\n"
            f"- Provide complete, runnable corrected code blocks whenever code modifications are suggested."
        )

    prompt_sections.append(f"User Message:\n{message.strip()}")
    final_prompt = "\n\n".join(prompt_sections)

    # Build contents array
    contents = clean_history(history or [])
    contents.append({
        "role": "user",
        "parts": [{"text": final_prompt}]
    })

    # Try requested model, and fallback if deprecated / not found
    candidate_models = [model_name] + [m for m in FALLBACK_MODELS if m != model_name]
    last_exc = None

    for candidate_model in candidate_models:
        try:
            with genai.Client(api_key=api_key) as client:
                response = client.models.generate_content(
                    model=candidate_model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        temperature=0.3,
                        max_output_tokens=8192
                    )
                )

            latency_ms = int((time.time() - start_time) * 1000)

            if not response or not getattr(response, "text", None) or not response.text.strip():
                continue

            answer = response.text.strip()

            # Update diagnostics
            diagnostics["total_success"] += 1
            diagnostics["last_success_time"] = datetime.now(timezone.utc).isoformat()
            diagnostics["last_latency_ms"] = latency_ms

            return answer, latency_ms, None

        except Exception as exc:
            last_exc = exc
            err_str = str(exc)
            # Automatic fallback on 503 (high demand), 429 (rate limits), 404 (model not found), or transient timeouts
            should_fallback = any(err_kw in err_str for err_kw in (
                "NOT_FOUND", "no longer available", "503", "UNAVAILABLE",
                "high demand", "RESOURCE_EXHAUSTED", "429", "timeout", "timed out"
            ))
            if should_fallback:
                logger.warning(
                    "Model '%s' encountered transient/availability error (%s). Trying next fallback model...",
                    candidate_model, err_str
                )
                time.sleep(0.5)
                continue
            else:
                break

    latency_ms = int((time.time() - start_time) * 1000)
    err_str = str(last_exc) if last_exc else "Empty response returned by model"
    logger.exception("Gemini API call failed: %s", err_str)

    diagnostics["total_errors"] += 1
    diagnostics["last_error_time"] = datetime.now(timezone.utc).isoformat()
    diagnostics["last_error_message"] = err_str

    # Classify errors accurately
    if "API_KEY_INVALID" in err_str or ("400" in err_str and "key" in err_str.lower()):
        return None, latency_ms, (401, {
            "success": False,
            "error": "The configured Gemini API key is invalid or unauthorized. Please verify your GEMINI_API_KEY in .env.",
            "code": "INVALID_API_KEY"
        })
    elif "503" in err_str or "UNAVAILABLE" in err_str or "high demand" in err_str.lower():
        return None, latency_ms, (503, {
            "success": False,
            "error": "Google's Gemini servers are currently experiencing high demand. Please click Retry in a few seconds.",
            "code": "MODEL_HIGH_DEMAND"
        })
    elif "RESOURCE_EXHAUSTED" in err_str or "429" in err_str:
        return None, latency_ms, (429, {
            "success": False,
            "error": "Gemini API rate limit or quota exceeded. Please wait a moment and try again.",
            "code": "QUOTA_EXCEEDED"
        })
    elif "NOT_FOUND" in err_str or "404" in err_str:
        return None, latency_ms, (404, {
            "success": False,
            "error": f"The requested model '{model_name}' was not found. Please set GEMINI_MODEL=gemini-3.1-flash-lite in your .env.",
            "code": "MODEL_NOT_FOUND"
        })
    elif "connection" in err_str.lower() or "timeout" in err_str.lower() or "network" in err_str.lower():
        return None, latency_ms, (502, {
            "success": False,
            "error": f"Network error communicating with Google Gemini API: {err_str}",
            "code": "NETWORK_ERROR"
        })
    else:
        return None, latency_ms, (500, {
            "success": False,
            "error": f"Gemini error: {err_str}",
            "code": "GEMINI_ERROR"
        })


def generate_offline_tutor_response(message: str, code: str = "", language: str = "") -> str:
    """Provides high-quality teacher persona explanations for common programming & compiler queries when external AI network is unavailable."""
    msg_low = message.lower()

    if "expected ';'" in msg_low or "semicolon" in msg_low:
        return (
            "### 🎓 Teacher's Explanation: Missing Semicolon (`expected ';'`) \n\n"
            "In languages like C, C++, Java, and C#, statements must end with a semicolon (`;`). "
            "The compiler reads your code sequentially, and when it sees the start of a new statement without a semicolon ending the previous one, "
            "it gets confused and reports an error.\n\n"
            "#### Why it happens:\n"
            "Look at the line immediately **before** the line where the error was reported. A statement was left without a semicolon terminator.\n\n"
            "#### How to fix it:\n"
            "Add a `;` at the end of the previous statement.\n\n"
            "```c\n"
            "// Incorrect:\n"
            "int x = 10\n"
            "return 0;\n\n"
            "// Correct:\n"
            "int x = 10;\n"
            "return 0;\n"
            "```"
        )
    elif "syntaxerror" in msg_low or "expected ':'" in msg_low or "colon" in msg_low:
        return (
            "### 🎓 Teacher's Explanation: Syntax Error (`expected ':'`)\n\n"
            "In Python, compound statements such as `def`, `if`, `for`, `while`, and `class` must end with a colon (`:`). "
            "The colon signals to Python that an indented code block will follow.\n\n"
            "#### How to fix it:\n"
            "Add a `:` to the end of your header statement.\n\n"
            "```python\n"
            "# Correct:\n"
            "def calculate_total(items):\n"
            "    return sum(items)\n"
            "```"
        )
    elif "zerodivision" in msg_low or "division by zero" in msg_low:
        return (
            "### 🎓 Teacher's Explanation: ZeroDivisionError\n\n"
            "A division by zero occurs when a number is divided by `0`, which is mathematically undefined and cannot produce a valid numeric result.\n\n"
            "#### How to fix it:\n"
            "Always guard against zero denominators with an `if` condition before performing division.\n\n"
            "```python\n"
            "if denominator != 0:\n"
            "    result = numerator / denominator\n"
            "else:\n"
            "    result = 0  # Safe fallback\n"
            "```"
        )
    elif "nameerror" in msg_low or "undefined" in msg_low or "not declared" in msg_low:
        return (
            "### 🎓 Teacher's Explanation: Undefined Identifier / Variable\n\n"
            "This error means you are using a variable or function name that has not been defined or declared in the current scope yet.\n\n"
            "#### How to fix it:\n"
            "1. Check for typos in the variable name.\n"
            "2. Ensure the variable is initialized before it is read.\n"
            "3. If defined in another function or block, ensure proper scoping or return value passing.\n"
        )
    return ""


# ===========================================================================
# Endpoints
# ===========================================================================

@chat_bp.route("/chat", methods=["POST"])
@chat_bp.route("/assistant/chat", methods=["POST"])
def handle_chat():
    """
    Primary chat endpoint:
    Accepts JSON: { "message": "...", "code": "...", "language": "...", "history": [...] }
    Returns JSON: { "success": true, "response": "...", "reply": "...", "latency_ms": 120 }
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": "Invalid request body. JSON object expected.",
            "code": "INVALID_JSON"
        }), 400

    raw_message = data.get("message", "")
    if not isinstance(raw_message, str):
        return jsonify({
            "success": False,
            "error": "Message must be a string.",
            "code": "INVALID_MESSAGE_TYPE"
        }), 400

    message = raw_message.strip()
    if not message:
        return jsonify({
            "success": False,
            "error": "Message cannot be empty. Please enter your question or prompt.",
            "code": "EMPTY_MESSAGE"
        }), 400

    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify({
            "success": False,
            "error": f"Message is too long ({len(message)} chars). Maximum allowed is {MAX_MESSAGE_LENGTH}.",
            "code": "MESSAGE_TOO_LONG"
        }), 400

    raw_code = data.get("code") if data.get("code") is not None else data.get("code_context", "")
    code = raw_code if isinstance(raw_code, str) else ""
    if len(code) > MAX_CODE_LENGTH:
        return jsonify({
            "success": False,
            "error": f"Code context is too large ({len(code)} chars). Maximum allowed is {MAX_CODE_LENGTH}.",
            "code": "CODE_TOO_LARGE"
        }), 400

    language = str(data.get("language", "Unknown")).strip()
    history = data.get("history", [])

    answer, latency_ms, error = execute_gemini_chat(
        message=message,
        code=code,
        language=language,
        history=history
    )

    if error:
        offline_ans = generate_offline_tutor_response(message, code, language)
        if offline_ans:
            return jsonify({
                "success": True,
                "response": offline_ans,
                "reply": offline_ans,
                "model": "offline-tutor-knowledgebase",
                "latency_ms": latency_ms,
                "offline_fallback": True,
                "has_code_context": bool(code and code.strip())
            }), 200

        status_code, err_payload = error
        if "error_details" not in err_payload:
            err_payload["error_details"] = {
                "what_happened": err_payload.get("error", "AI assistant request failed."),
                "why_it_happened": "External AI model endpoint connection error or rate limit.",
                "problem_type": "system_problem",
                "suggested_action": "Check internet connectivity and try again in a few moments."
            }
        return jsonify(err_payload), status_code

    _, model_name = get_gemini_config()

    return jsonify({
        "success": True,
        "response": answer,
        "reply": answer,  # Both keys populated for compatibility
        "model": model_name,
        "latency_ms": latency_ms,
        "has_code_context": bool(code and code.strip())
    }), 200


@chat_bp.route("/health", methods=["GET"])
def api_health():
    """
    Real-time diagnostics and health check endpoint:
    Reports separate statuses for:
    - Flask Server: Online/Offline
    - Gemini Configuration: Configured/Missing
    - Gemini Connection: Connected/Failed
    And exact setup instructions when unconfigured.
    """
    key, model_name = get_gemini_config()
    key_configured = bool(key and len(key) > 5)

    # Database connectivity check
    db_status = "connected"
    try:
        db.session.execute(db.text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    # Determine connection status
    connection_status = "Not Configured"
    test_ping = request.args.get("ping", "false").lower() == "true"

    if key_configured:
        if test_ping or (diagnostics["total_requests"] == 0 and diagnostics["last_error_time"] is None):
            # Attempt a minimal ping
            ans, lat, err = execute_gemini_chat("ping")
            if not err:
                connection_status = "Connected"
            else:
                connection_status = "Failed"
        else:
            if diagnostics["total_success"] > 0 and (diagnostics["last_error_time"] is None or diagnostics["last_success_time"] > diagnostics["last_error_time"]):
                connection_status = "Connected"
            elif diagnostics["last_error_message"]:
                connection_status = "Failed"
            else:
                connection_status = "Configured"

    setup_instructions = [
        "1. Obtain a free Google Gemini API key from: https://aistudio.google.com/app/apikey",
        "2. Open the .env file in the project root: c:\\ai code review\\.env",
        "3. Set GEMINI_API_KEY=your_actual_api_key_here",
        "4. Save the file. The server automatically reloads with the new key.",
        "5. Alternatively, use the 'Configure Key' button in the AI Assistant panel."
    ]

    return jsonify({
        "status": "healthy" if db_status == "connected" else "degraded",
        "app": "AI CodeReview Pro",
        "version": "2.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "database": db_status,
        "flask_server": "Online",
        "gemini_configuration": "Configured" if key_configured else "Missing",
        "gemini_connection": connection_status,
        "setup_instructions": setup_instructions if not key_configured else [],
        "ai_provider": {
            "name": "Google Gemini",
            "sdk": "google-genai",
            "model": model_name,
            "configured": key_configured,
            "key_status": "present" if key_configured else "missing",
            "total_requests": diagnostics["total_requests"],
            "total_success": diagnostics["total_success"],
            "total_errors": diagnostics["total_errors"],
            "last_success_time": diagnostics["last_success_time"],
            "last_error_time": diagnostics["last_error_time"],
            "last_error_message": diagnostics["last_error_message"],
            "last_latency_ms": diagnostics["last_latency_ms"],
        }
    }), 200


@chat_bp.route("/chat/test", methods=["POST"])
def test_connection():
    """Directly test the Gemini API with a sample prompt."""
    answer, latency_ms, error = execute_gemini_chat(
        message="Hello! Respond with: 'Gemini is connected successfully.'"
    )
    if error:
        status_code, err_payload = error
        return jsonify(err_payload), status_code

    return jsonify({
        "success": True,
        "response": answer,
        "reply": answer,
        "latency_ms": latency_ms
    }), 200


@chat_bp.route("/chat/configure-key", methods=["POST"])
def configure_gemini_key():
    """
    Safely saves GEMINI_API_KEY into the .env file and tests connection immediately.
    """
    data = request.get_json(silent=True) or {}
    api_key = (data.get("api_key") or "").strip()

    if not api_key:
        return jsonify({"success": False, "error": "API key cannot be empty."}), 400

    env_path = Path(current_app.root_path).parent / ".env"
    lines = []
    found = False

    if env_path.exists():
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("GEMINI_API_KEY="):
                    lines.append(f"GEMINI_API_KEY={api_key}\n")
                    found = True
                else:
                    lines.append(line)

    if not found:
        lines.append(f"GEMINI_API_KEY={api_key}\n")

    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    os.environ["GEMINI_API_KEY"] = api_key
    load_dotenv(env_path, override=True)

    # Test the newly saved key immediately
    answer, latency, err = execute_gemini_chat("Respond with: 'Gemini connection verified'")
    if err:
        return jsonify({
            "success": False,
            "error": f"Key was saved to .env, but connection test failed: {err[1].get('error')}",
            "connected": False
        }), 400

    return jsonify({
        "success": True,
        "message": "Gemini API key configured and connection verified successfully!",
        "connected": True,
        "test_reply": answer
    }), 200
