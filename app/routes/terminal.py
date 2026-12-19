"""
app/routes/terminal.py
Real-Time Interactive Terminal Endpoints for Multi-Language Sandbox Execution.

Endpoints:
- POST /api/terminal/start   (Initiate process/container with live stdin/stdout)
- POST /api/terminal/execute (Batch or interactive execution alias)
- POST /api/terminal/input   (Write live line to running program's stdin)
- GET  /api/terminal/output  (Stream output via SSE or poll by offset)
- POST /api/terminal/stop    (Terminate session and clean up sandbox)
"""

from flask import Blueprint, request, jsonify, Response
from flask_login import login_required, current_user

from app.services.terminal_manager import TerminalSessionManager
from app.services.docker_executor import DockerExecutionManager

terminal_bp = Blueprint("terminal", __name__, url_prefix="/api/terminal")


@terminal_bp.post("/execute")
@terminal_bp.post("/start")
@login_required
def start_terminal_session():
    """Starts an execution session for submitted code (batch or interactive mode)."""
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").replace("\r\n", "\n").rstrip()
    language = (data.get("language") or "Python").strip()
    filename = data.get("filename")
    mode = (data.get("mode") or "interactive").lower()
    stdin_input = data.get("stdin", "")
    timeout = int(data.get("timeout", 10))

    if not code.strip():
        return jsonify({
            "success": False,
            "error": "No source code provided.",
            "error_details": {
                "what_happened": "Empty source code was submitted for execution.",
                "why_it_happened": "The code editor did not contain any executable instructions.",
                "problem_type": "code_problem",
                "suggested_action": "Enter or upload your code in the editor before clicking Run Code."
            }
        }), 400

    if mode == "batch":
        result = DockerExecutionManager.execute_code(
            code=code,
            language=language,
            stdin_input=stdin_input,
            timeout_seconds=timeout
        )
        status_code = 200 if result.get("success") else 400
        return jsonify(result), status_code

    result = TerminalSessionManager.start_session(
        code=code,
        language=language,
        user_id=current_user.id,
        filename=filename
    )

    if not result.get("success") and "error_details" not in result:
        result["error_details"] = {
            "what_happened": f"Execution could not be started for {language}.",
            "why_it_happened": result.get("error", "Process initialization or compilation error."),
            "problem_type": "system_problem" if "unsupported" in result.get("error", "").lower() else "code_problem",
            "suggested_action": "Check language syntax and runtime requirements, then try again."
        }

    status_code = 200 if result.get("success") else 400
    return jsonify(result), status_code


@terminal_bp.post("/input")
@login_required
def send_terminal_input():
    """Writes user input line to running program stdin."""
    data = request.get_json(silent=True) or {}
    execution_id = data.get("execution_id") or data.get("session_id")
    text = data.get("input", "")

    if not execution_id:
        return jsonify({"success": False, "error": "Missing execution_id or session_id."}), 400

    result = TerminalSessionManager.write_input(
        execution_id=execution_id,
        text=text,
        user_id=current_user.id
    )

    status_code = 200 if result.get("success") else 400
    return jsonify(result), status_code


@terminal_bp.get("/output")
@terminal_bp.get("/output/<path:route_session_id>")
@login_required
def get_terminal_output(route_session_id=None):
    """
    Fetches real-time output.
    Supports:
    - SSE streaming: ?execution_id=...&stream=true
    - Long polling:  ?execution_id=...&offset=123&wait=1.0
    - Route param:   /output/<execution_id>
    """
    execution_id = route_session_id or request.args.get("execution_id") or request.args.get("session_id")
    if not execution_id:
        return jsonify({"success": False, "error": "Missing execution_id or session_id"}), 400

    is_stream = request.args.get("stream", "false").lower() == "true"

    if is_stream:
        # Return Server-Sent Events (SSE) stream
        return Response(
            TerminalSessionManager.stream_output(execution_id, current_user.id),
            mimetype="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
                "Connection": "keep-alive"
            }
        )

    # Offset polling
    try:
        offset = int(request.args.get("offset", 0))
    except (ValueError, TypeError):
        offset = 0

    wait_seconds = min(5.0, max(0.0, float(request.args.get("wait", 0.5))))

    result = TerminalSessionManager.get_output(
        execution_id=execution_id,
        offset=offset,
        user_id=current_user.id,
        wait_seconds=wait_seconds
    )

    status_code = 200 if result.get("success") else 400
    return jsonify(result), status_code


@terminal_bp.post("/stop")
@login_required
def stop_terminal_session():
    """Terminates an execution session and cleans up containers."""
    data = request.get_json(silent=True) or {}
    execution_id = data.get("execution_id") or data.get("session_id")

    if not execution_id:
        return jsonify({"success": False, "error": "Missing execution_id or session_id."}), 400

    result = TerminalSessionManager.stop_session(
        execution_id=execution_id,
        user_id=current_user.id
    )

    status_code = 200 if result.get("success") else 400
    return jsonify(result), status_code
