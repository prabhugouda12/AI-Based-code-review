"""
app/routes/compilers.py
API endpoints for Multi-Language Compiler Registry and Execution Manager.

Endpoints:
- GET  /api/compilers/status    (Live availability of all 10 compilers)
- GET  /api/compilers           (Alias for status)
- POST /api/compilers/execute   (Compile and run user code in sandbox)
"""

from flask import Blueprint, request, jsonify
from flask_login import login_required
from app.services.docker_executor import DockerExecutionManager

compilers_bp = Blueprint("compilers", __name__, url_prefix="/api/compilers")


@compilers_bp.get("/")
@compilers_bp.get("")
@compilers_bp.get("/status")
def get_compiler_status():
    """
    Returns real-time status of all 10 compilers, Docker daemon health,
    and setup instructions.
    """
    refresh = request.args.get("refresh", "false").lower() == "true"
    status_report = DockerExecutionManager.get_compiler_status(force_refresh=refresh)
    languages_dict = status_report.get("languages", {})
    compilers_list = [
        {
            "language": lang,
            "installed": info.get("available", False),
            "status": "Available" if info.get("available") else "Missing / Docker Required",
            "toolchain": info.get("compiler_name", "Unknown"),
            "environment": info.get("environment", "Unknown"),
            **info
        }
        for lang, info in languages_dict.items()
    ]
    return jsonify({
        "success": True,
        "compilers": compilers_list,
        "languages": languages_dict,
        "docker": status_report.get("docker", {}),
        "data": status_report
    }), 200


@compilers_bp.post("/execute")
@login_required
def execute_code():
    """
    Compiles and executes submitted code inside an isolated sandbox.
    Captures stdout, stderr, compile errors, execution time, and exit code.
    """
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip()
    language = (data.get("language") or "Python").strip()
    stdin_input = data.get("stdin", "")
    timeout = int(data.get("timeout", 10))

    if not code:
        return jsonify({
            "success": False,
            "error": "No source code provided to compile or execute."
        }), 400

    result = DockerExecutionManager.execute_code(
        code=code,
        language=language,
        stdin_input=stdin_input,
        timeout_seconds=timeout
    )

    status_code = 200 if result.get("success") else 400
    return jsonify(result), status_code
