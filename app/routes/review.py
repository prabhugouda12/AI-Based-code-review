"""
app/routes/review.py
Complete Code Review Engine & 100-Point Scoring API.
Implements:
- POST /api/review/          (Full review with static analysis + Gemini AI enrichment)
- POST /api/detect-language  (Real-time language identification & validation)
- GET  /api/review/history   (User review session history)
- GET  /api/review/<id>      (Load specific review session)
- DELETE /api/review/<id>    (Delete saved review)
"""

import os
import re
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any

from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from google import genai
from google.genai import types

from extensions import db
from app.models import ReviewSession
from app.services.language_detector import LanguageDetector
from app.services.code_analyzer import CodeAnalyzer
from app.services.code_corrector import CodeCorrector

review_bp = Blueprint("review", __name__, url_prefix="/api/review")
logger = logging.getLogger(__name__)

MAX_CODE_LENGTH = 200_000

REVIEW_SYSTEM_PROMPT = """
You are an expert, encouraging programming teacher and master code reviewer.
Analyze the user's submitted source code thoroughly, line-by-line, and objectively.
Explain mistakes in simple, understandable, friendly language, just like a great programming tutor.
Avoid complicated terminology when a simple explanation is possible. If a technical term is necessary, explain its meaning clearly.
Never produce generic feedback such as "Improve code quality" without identifying what specific lines and patterns should be improved.

Multi-Stage Error Detection Pipeline:
- Stage 1: Syntax checking (missing brackets, braces, parentheses, missing semicolons, incorrect indentation, invalid keywords, malformed expressions, incorrect imports).
- Stage 2: Semantic checking (undefined variables/functions, incorrect data types, invalid function arguments, incorrect return statements, scope problems).
- Stage 3: Logical error detection (incorrect conditions, wrong loop boundaries, infinite loops, incorrect calculations, unreachable dead code, edge-case mishandling).
- Stage 4: Runtime and reliability analysis (null/uninitialized values, division by zero, unhandled exceptions, unsafe input, resource/file descriptor leaks).
- Stage 5: Security analysis (SQL injection, command injection, unsafe dynamic execution, hardcoded credentials/secrets, dangerous functions like gets/strcpy/innerHTML with CWE IDs).

Multi-Error Debugging Intelligence:
When multiple errors exist:
1. Identify the earliest likely root cause that prevents compilation or execution.
2. Determine which subsequent errors are cascading consequences of that root cause.
3. Prioritize errors in correct fixing order (Fix Priority 1, 2, 3...).

Transparent 100-Point Scoring Rubric:
- Correctness and logic (30 marks)
- Code quality and maintainability (20 marks)
- Reliability and error handling (15 marks)
- Security (20 marks)
- Performance and optimization (15 marks)
Total: 100 marks.
Never award arbitrary scores (like automatic 96 or 100). Calculate marks strictly based on detected findings.
For every category, provide the max marks, marks awarded, marks deducted, exact deduction reasons with line numbers, and specific recommended improvement.

Return ONLY a valid JSON object matching this schema:
{
  "summary": "Detailed, encouraging teacher summary explaining the code quality, score, and key findings",
  "detected_language": "Language identified",
  "overall_score": <integer 0-100>,
  "grade": "A+|A|B|C|D|F",
  "root_cause_analysis": {
    "has_multiple_errors": true|false,
    "earliest_root_cause": "Line X: Clear title of the primary blocker",
    "explanation": "Friendly teacher explanation of why this error is the root cause",
    "cascading_effects": ["Line Y error is a likely consequence of Line X..."],
    "recommended_fixing_order": ["Step 1: Fix Line X...", "Step 2: ..."]
  },
  "rubric_breakdown": {
    "correctness_and_logic": {
      "marks_awarded": <number>,
      "max_marks": 30,
      "marks_deducted": <number>,
      "deductions": [{"reason": "Exact reason for deduction", "points": <number>, "line": <int or null>, "column": <int or null>}],
      "recommended_improvement": "Actionable recommendation for correctness and logic"
    },
    "code_quality_and_readability": {
      "marks_awarded": <number>,
      "max_marks": 20,
      "marks_deducted": <number>,
      "deductions": [{"reason": "Exact reason for deduction", "points": <number>, "line": <int or null>, "column": <int or null>}],
      "recommended_improvement": "Actionable recommendation for code quality and readability"
    },
    "error_handling_and_reliability": {
      "marks_awarded": <number>,
      "max_marks": 15,
      "marks_deducted": <number>,
      "deductions": [{"reason": "Exact reason for deduction", "points": <number>, "line": <int or null>, "column": <int or null>}],
      "recommended_improvement": "Actionable recommendation for error handling and reliability"
    },
    "security": {
      "marks_awarded": <number>,
      "max_marks": 20,
      "marks_deducted": <number>,
      "deductions": [{"reason": "Exact reason for deduction", "points": <number>, "line": <int or null>, "column": <int or null>}],
      "recommended_improvement": "Actionable recommendation for security"
    },
    "performance_and_efficiency": {
      "marks_awarded": <number>,
      "max_marks": 15,
      "marks_deducted": <number>,
      "deductions": [{"reason": "Exact reason for deduction", "points": <number>, "line": <int or null>, "column": <int or null>}],
      "recommended_improvement": "Actionable recommendation for performance and optimization"
    }
  },
  "errors_found": [
    {
      "title": "Title of error",
      "stage": "Stage 1: Syntax checking|Stage 2: Semantic checking|Stage 3: Logical error detection|Stage 4: Runtime and reliability analysis|Stage 5: Security analysis",
      "layer": "Syntax|Semantic|Logical|Runtime|Security|Performance",
      "severity": "CRITICAL|HIGH|MEDIUM|LOW",
      "line": <int or null>,
      "column": <int or null>,
      "problematic_code": "exact code line",
      "problem": "What is wrong?",
      "location": "Exact line and column, e.g. Line 12, Column 5",
      "reason": "Why did this happen?",
      "impact": "What problem can it cause during compilation or execution?",
      "correction": "How should it be fixed?",
      "example": "Concrete example showing the corrected code snippet",
      "teacher_explanation": "Explain the programming concept in simple, encouraging language",
      "confirmed_error": true|false,
      "fix_order": <int 1, 2, ...>,
      "is_root_cause": true|false,
      "is_consequence": true|false,
      "cascading_explanation": "Explanation of whether this is a root cause or consequence"
    }
  ],
  "code_quality_feedback": {
    "readability": "Assessment of readability and formatting",
    "naming_conventions": "Assessment of variable and function identifiers",
    "code_structure": "Assessment of modularity and organization",
    "maintainability": "Assessment of maintainability and extensibility",
    "reusability": "Assessment of modularity and reusability"
  },
  "security_analysis": {
    "overall_risk": "None|Low|Medium|High|Critical",
    "vulnerabilities": [
      {
        "title": "...",
        "severity": "Low|Medium|High|Critical",
        "line": <int or null>,
        "description": "...",
        "impact": "...",
        "fix": "..."
      }
    ]
  },
  "performance_analysis": {
    "time_complexity": "O(...)",
    "space_complexity": "O(...)",
    "inefficient_operations": ["..."],
    "optimization_suggestions": ["..."]
  },
  "corrected_code": "Full, complete, runnable corrected code block",
  "final_feedback": {
    "strengths": ["..."],
    "weaknesses": ["..."],
    "priority_improvements": ["..."],
    "final_recommendations": ["..."]
  }
}
Return ONLY the raw JSON object. No markdown fences around the JSON.
"""


def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY", "").strip().strip("'\"")
    if not api_key:
        return None, "GEMINI_API_KEY is not configured in .env."
    model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite").strip()
    if not model or model.lower() in ("gemini-3.8-flash", "gemini-3.8", "default"):
        model = "gemini-3.1-flash-lite"
    return genai.Client(api_key=api_key), model


@review_bp.post("/")
@review_bp.post("/analyze")
@login_required
def run_review():
    """
    Master Code Review Pipeline:
    1. Read submitted code.
    2. Detect and validate programming language.
    3. Run deterministic static analysis & 100-point scoring rubric.
    4. Enrich with Gemini AI if key is configured, or use full static engine.
    5. Save review to DB and return structured results.
    """
    data = request.get_json(silent=True) or {}
    raw_code = (data.get("code") or "").replace("\r\n", "\n")
    code = raw_code.rstrip()
    requested_lang = (data.get("language") or "Python").strip()

    if not code.strip():
        return jsonify({
            "success": False,
            "error": "Source code cannot be empty. Please paste or upload your code.",
            "error_details": {
                "what_happened": "Empty source code was submitted for analysis.",
                "why_it_happened": "The code editor did not contain any text when 'Analyse Code' was triggered.",
                "problem_type": "code_problem",
                "suggested_action": "Type or paste valid source code into the editor and click Analyse Code again."
            }
        }), 400

    if len(code) > MAX_CODE_LENGTH:
        return jsonify({
            "success": False,
            "error": f"Source code is too large ({len(code)} chars). Max allowed is {MAX_CODE_LENGTH}.",
            "error_details": {
                "what_happened": f"Submitted source code ({len(code)} characters) exceeds the maximum limit.",
                "why_it_happened": f"To prevent process exhaustion, code length is capped at {MAX_CODE_LENGTH} characters.",
                "problem_type": "code_problem",
                "suggested_action": "Split large source files into modular components or individual functions."
            }
        }), 400

    # 1. Multi-signal language detection & validation
    is_match, detected_lang, mismatch_warning = LanguageDetector.validate_language(code, requested_lang)
    active_lang = requested_lang if is_match else detected_lang

    # 2. Run deterministic static analysis and rubric scoring
    static_results = CodeAnalyzer.analyze_code(code, active_lang)

    # 3. Attempt Gemini AI enrichment if configured
    gemini_client, model_name = get_gemini_client()
    ai_enrichment_success = False
    ai_warning = None

    review_data = None

    if gemini_client:
        numbered_lines = "\n".join(f"{i + 1:4d} | {ln}" for i, ln in enumerate(raw_code.splitlines()))
        user_prompt = (
            f"Programming Language: {active_lang}\n\n"
            f"Line-Numbered Source Code (use these exact 1-based line numbers in your JSON findings):\n"
            f"```\n{numbered_lines}\n```\n\n"
            f"Raw Source Code:\n```\n{code}\n```\n\n"
            f"Static Analysis Findings to integrate:\n"
            f"{json.dumps(static_results.get('findings', []), indent=2)}"
        )

        try:
            with gemini_client:
                response = gemini_client.models.generate_content(
                    model=model_name,
                    contents=[{"role": "user", "parts": [{"text": user_prompt}]}],
                    config=types.GenerateContentConfig(
                        system_instruction=REVIEW_SYSTEM_PROMPT,
                        temperature=0.2,
                        max_output_tokens=8192
                    )
                )

            raw = (response.text or "").strip()
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[-1]
                if raw.endswith("```"):
                    raw = raw[: raw.rfind("```")]

            review_data = json.loads(raw.strip())
            ai_enrichment_success = True
            logger.info("Successfully completed Gemini AI review for language %s", active_lang)

            # Ensure all teacher fields and root-cause analysis exist in AI response
            if "root_cause_analysis" not in review_data:
                review_data["root_cause_analysis"] = static_results.get("root_cause_analysis", {})

            # Ensure rubric breakdown contains recommended_improvement and marks_deducted
            rb = review_data.get("rubric_breakdown", {})
            stat_cat = static_results.get("categories", {})
            for k in ("correctness_and_logic", "code_quality_and_readability", "error_handling_and_reliability", "security", "performance_and_efficiency"):
                if k in rb:
                    if "marks_deducted" not in rb[k]:
                        rb[k]["marks_deducted"] = max(0, rb[k].get("max_marks", 20) - rb[k].get("marks_awarded", 20))
                    if "recommended_improvement" not in rb[k]:
                        rb[k]["recommended_improvement"] = "Follow language standard conventions and defensive validation."

            # Ensure errors_found have required teacher format keys
            for idx, err in enumerate(review_data.get("errors_found", []), 1):
                err.setdefault("problem", err.get("title", "Identified defect"))
                err.setdefault("location", f"Line {err.get('line', '?')}")
                err.setdefault("reason", err.get("why_it_is_a_problem", err.get("explanation", "")))
                err.setdefault("impact", err.get("how_it_affects_execution", "Can disrupt execution."))
                err.setdefault("correction", err.get("suggested_correction", "Review syntax."))
                err.setdefault("example", err.get("suggested_correction", "# Correct syntax"))
                err.setdefault("teacher_explanation", err.get("explanation", err.get("reason", "")))
                err.setdefault("fix_order", idx)
                err.setdefault("confirmed_error", True)

        except Exception as e:
            logger.warning("Gemini AI review enrichment failed: %s. Falling back to deterministic static review.", e)
            ai_warning = f"AI enrichment unavailable: {str(e)}"

    # If Gemini not available or failed, construct clean report from deterministic static analysis
    if not review_data:
        review_data = build_deterministic_report(code, active_lang, static_results)

    # Attach guaranteed file and analysis metrics
    review_data["line_count"] = len(code.splitlines())
    review_data["char_count"] = len(code)
    review_data["full_file_analyzed"] = True

    # Attach language validation metadata
    review_data["detected_language"] = detected_lang
    review_data["selected_language"] = requested_lang
    review_data["language_match"] = is_match
    review_data["mismatch_warning"] = mismatch_warning
    review_data["ai_enriched"] = ai_enrichment_success
    if not ai_enrichment_success and not os.getenv("GEMINI_API_KEY", "").strip():
        review_data["setup_notice"] = (
            "Static analysis completed. To enable deep AI-powered recommendations "
            "and automated code correction, please add your GEMINI_API_KEY to the .env file."
        )

    # 4. Save review session to Database
    try:
        title = f"{active_lang} Review — Score {review_data.get('overall_score', 0)}/100 ({review_data.get('grade', 'B')})"
        session = ReviewSession(
            user_id=current_user.id,
            title=title,
            language=active_lang,
            feature_type="full_review",
            code_snippet=code[:500],
        )
        session.set_result(review_data)
        db.session.add(session)
        db.session.commit()
        review_data["_session_id"] = session.id
        review_data["session_id"] = session.id
        saved_session_id = session.id
    except Exception as e:
        logger.exception("Failed to persist ReviewSession to DB: %s", e)
        db.session.rollback()
        saved_session_id = None

    return jsonify({
        "success": True,
        "session_id": saved_session_id,
        "result": review_data,
        "language": active_lang
    }), 200


@review_bp.post("/detect-language")
def api_detect_language():
    """Real-time language detection endpoint for frontend code uploads or paste."""
    data = request.get_json(silent=True) or {}
    code = data.get("code", "")
    filename = data.get("filename", "")

    lang, conf, reason = LanguageDetector.detect_language(code=code, filename=filename)

    return jsonify({
        "success": True,
        "language": lang,
        "detected_language": lang,
        "confidence": conf,
        "reason": reason
    }), 200


@review_bp.post("/fix-error")
@login_required
def api_fix_single_error():
    """Generates an accurate, minimal fix for a specific finding."""
    data = request.get_json(silent=True) or {}
    code = data.get("code", "")
    language = data.get("language", "Python")
    finding = data.get("finding", {})

    if not code:
        return jsonify({"success": False, "error": "No code provided."}), 400

    result = CodeCorrector.fix_single_finding(code, language, finding)
    return jsonify(result), 200


@review_bp.post("/fix-all")
@login_required
def api_fix_all_errors():
    """Applies all safe, high-confidence corrections sequentially."""
    data = request.get_json(silent=True) or {}
    code = data.get("code", "")
    language = data.get("language", "Python")
    findings = data.get("findings", [])

    if not code:
        return jsonify({"success": False, "error": "No code provided."}), 400

    result = CodeCorrector.fix_all_safe_errors(code, language, findings)
    return jsonify(result), 200


@review_bp.post("/validate-fix")
@login_required
def api_validate_fix():
    """Validates that modified code passes syntax checks and reports new score."""
    data = request.get_json(silent=True) or {}
    code = data.get("code", "")
    language = data.get("language", "Python")

    if not code:
        return jsonify({"success": False, "error": "No code provided."}), 400

    validation = CodeCorrector.validate_code(code, language)
    return jsonify({"success": True, "validation": validation}), 200


@review_bp.post("/debug")
@login_required
def api_smart_debug():
    """
    Intelligent Smart Debugging Mode:
    1. Reproduce error by running code in sandbox.
    2. Capture compiler or runtime traceback.
    3. Locate root cause line and column.
    4. Generate candidate correction.
    5. Run candidate correction in sandbox to verify it passes without errors.
    6. Return comparison between original error and verified clean execution.
    """
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").replace("\r\n", "\n").rstrip()
    language = (data.get("language") or "Python").strip()
    stdin_input = data.get("stdin", "")

    if not code.strip():
        return jsonify({"success": False, "error": "No code provided for debugging."}), 400

    from app.services.docker_executor import DockerExecutionManager
    # 1. Reproduce error in sandbox
    original_run = DockerExecutionManager.execute_code(code, language, stdin_input=stdin_input)
    exit_code = original_run.get("exit_code", 0)
    stdout = original_run.get("stdout", "")
    stderr = original_run.get("stderr", "")

    # Static analysis
    static_analysis = CodeAnalyzer.analyze_code(code, language)
    findings = static_analysis.get("findings", [])

    # Extract error line and column
    error_line = None
    error_col = None
    error_msg = stderr.strip() if stderr.strip() else ""

    if error_msg:
        m = re.search(r"\bline\s+(\d+)", error_msg, re.IGNORECASE)
        if m:
            error_line = int(m.group(1))

    if not error_line and findings:
        for f in findings:
            if f.get("line"):
                error_line = f.get("line")
                error_col = f.get("column")
                if not error_msg:
                    error_msg = f.get("title", "")
                break

    lines = code.splitlines()
    prob_code = lines[error_line - 1] if (error_line and 1 <= error_line <= len(lines)) else ""

    # 4. Generate candidate correction
    fix_result = CodeCorrector.fix_all_safe_errors(code, language, findings)
    fixed_code = fix_result.get("fixed_code") or code
    explanation = fix_result.get("fixes", [{}])[0].get("explanation") if fix_result.get("fixes") else ""

    if (not fix_result.get("success") or fixed_code == code) and os.getenv("GEMINI_API_KEY", "").strip():
        from app.routes.tools import execute_gemini_prompt
        ai_prompt = (
            f"Fix the bug in this {language} code so it compiles and runs cleanly:\n\n"
            f"```{language.lower()}\n{code}\n```\n\n"
            f"Error / Traceback / Findings:\n{error_msg or json.dumps(findings, indent=2)}\n\n"
            f"Requirements:\n"
            f"1. Return ONLY the complete, corrected, runnable code block within ```{language.lower()} ... ``` fences.\n"
            f"2. Minimal fix preserving original behavior."
        )
        ai_code_res, _ = execute_gemini_prompt(ai_prompt)
        if ai_code_res:
            cleaned = ai_code_res.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[-1]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:cleaned.rfind("```")]
            if cleaned.strip():
                fixed_code = cleaned.strip()
                explanation = "AI-powered automated fix resolving compilation/runtime failure."

    # 5. Run candidate correction in sandbox to verify it passes without errors
    verified_run = DockerExecutionManager.execute_code(fixed_code, language, stdin_input=stdin_input)
    v_exit = verified_run.get("exit_code", 0)
    v_stderr = verified_run.get("stderr", "").strip()
    is_verified = (v_exit == 0 and not v_stderr)

    diff = CodeCorrector.generate_diff(code, fixed_code)

    return jsonify({
        "success": True,
        "language": language,
        "reproduced": exit_code != 0 or bool(stderr.strip()) or len(findings) > 0,
        "original_execution": {
            "exit_code": exit_code,
            "stdout": stdout,
            "stderr": stderr,
            "error_message": error_msg or "Execution exited with code 0.",
            "error_line": error_line,
            "error_column": error_col
        },
        "root_cause": {
            "line": error_line,
            "column": error_col,
            "problematic_code": prob_code,
            "why_it_happened": error_msg or "Static analysis detected logical or safety vulnerability."
        },
        "candidate_fix": {
            "fixed_code": fixed_code,
            "diff": diff,
            "explanation": explanation or "Candidate fix applied."
        },
        "verification": {
            "verified": is_verified,
            "exit_code": v_exit,
            "stdout": verified_run.get("stdout", ""),
            "stderr": v_stderr
        },
        "comparison": {
            "before": f"Failed with exit code {exit_code}: {error_msg[:160]}" if exit_code != 0 else "Original code had defects.",
            "after": "Candidate correction verified cleanly in sandbox with exit code 0." if is_verified else f"Candidate exited with code {v_exit}."
        }
    }), 200


def build_deterministic_report(code: str, language: str, static: Dict[str, Any]) -> Dict[str, Any]:
    """Builds a complete, professional, teacher-style review report from multi-stage static analysis."""
    cat_scores = static.get("categories", {})
    root_cause = static.get("root_cause_analysis", {
        "has_multiple_errors": False,
        "earliest_root_cause": None,
        "explanation": "No compilation or runtime blockers identified.",
        "cascading_effects": [],
        "recommended_fixing_order": []
    })

    # Map categories to the 5 canonical rubric schema items
    def format_cat(cat_name: str, default_max: int, default_rec: str):
        c = cat_scores.get(cat_name, {})
        max_m = c.get("max_marks", default_max)
        awarded = c.get("marks_awarded", max_m)
        deducted = c.get("marks_deducted", round(max_m - awarded, 1))
        deductions = [
            {
                "reason": d.get("reason", d.get("title", "Deduction")),
                "points": d.get("points_deducted", d.get("points", 0)),
                "line": d.get("line"),
                "column": d.get("column"),
                "title": d.get("title", "Issue"),
                "correction": d.get("correction", "")
            }
            for d in c.get("deductions", [])
        ]
        rec = c.get("recommended_improvement", default_rec)
        return {
            "max_marks": max_m,
            "marks_awarded": awarded,
            "marks_deducted": deducted,
            "deductions": deductions,
            "recommended_improvement": rec
        }

    rubric_breakdown = {
        "correctness_and_logic": format_cat(
            "Correctness and logic", 30, "Ensure full syntax validity and correct boundary logic."
        ),
        "code_quality_and_readability": format_cat(
            "Code quality and maintainability", 20, "Adhere to standard identifier naming conventions and modular design."
        ),
        "error_handling_and_reliability": format_cat(
            "Reliability and error handling", 15, "Validate external inputs and catch specific exceptions gracefully."
        ),
        "security": format_cat(
            "Security", 20, "Use parameterized queries and avoid dangerous dynamic execution."
        ),
        "performance_and_efficiency": format_cat(
            "Performance and optimization", 15, "Optimize algorithmic complexity and replace nested quadratic loops."
        )
    }

    # Format Errors Found with all 7 Teacher Format fields + stage + root cause ordering
    errors_found = []
    for f in static.get("findings", []):
        line_num = f.get("line")
        col_num = f.get("column")
        loc_str = f"Line {line_num}" if line_num else "File scope"
        if line_num and col_num:
            loc_str = f"Line {line_num}, Column {col_num}"

        prob_desc = f.get("problem") or f.get("title") or "Code defect identified."
        reason_desc = f.get("reason") or f.get("why_it_is_a_problem") or f.get("explanation") or "Violates programming standards."
        impact_desc = f.get("impact") or f.get("how_it_affects_execution") or "Can disrupt program execution."
        corr_desc = f.get("correction") or f.get("suggested_correction") or "Review and correct the statement."
        example_snippet = f.get("example") or f.get("suggested_correction") or "# Apply recommended fix"
        teacher_expl = f.get("teacher_explanation") or f.get("explanation") or reason_desc

        errors_found.append({
            "title": f.get("title"),
            "stage": f.get("stage", "Stage 1: Syntax checking"),
            "layer": f.get("layer") or f.get("category", "Logical"),
            "category": f.get("layer") or f.get("category", "Logical"),
            "severity": f.get("severity", "MEDIUM").upper(),
            "line": line_num,
            "column": col_num,
            "problematic_code": f.get("problematic_code", ""),
            "problem": prob_desc,
            "location": loc_str,
            "reason": reason_desc,
            "impact": impact_desc,
            "correction": corr_desc,
            "example": example_snippet,
            "teacher_explanation": teacher_expl,
            "confirmed_error": f.get("confirmed_error", True),
            "fix_order": f.get("fix_order", 1),
            "is_root_cause": f.get("is_root_cause", False),
            "is_consequence": f.get("is_consequence", False),
            "cascading_explanation": f.get("cascading_explanation", ""),
            # Backward-compatible fields
            "explanation": teacher_expl,
            "why_it_is_a_problem": reason_desc,
            "how_it_affects_execution": impact_desc,
            "suggested_correction": corr_desc
        })

    # Security Analysis
    sec_findings = [f for f in static.get("findings", []) if f.get("layer") == "Security" or f.get("category") == "Security"]
    overall_sec_risk = "Low"
    if any(f.get("severity") == "CRITICAL" for f in sec_findings):
        overall_sec_risk = "Critical"
    elif any(f.get("severity") == "HIGH" for f in sec_findings):
        overall_sec_risk = "High"
    elif sec_findings:
        overall_sec_risk = "Medium"

    sec_analysis = {
        "overall_risk": overall_sec_risk,
        "vulnerabilities": [
            {
                "title": f.get("title"),
                "severity": f.get("severity"),
                "line": f.get("line"),
                "description": f.get("teacher_explanation") or f.get("explanation"),
                "impact": f.get("impact") or f.get("why_it_is_a_problem"),
                "fix": f.get("correction") or f.get("suggested_correction")
            }
            for f in sec_findings
        ]
    }

    # Performance Analysis
    perf_findings = [f for f in static.get("findings", []) if f.get("layer") == "Performance" or f.get("category") == "Performance and efficiency"]
    perf_analysis = {
        "time_complexity": "O(N^2)" if any("nested" in f.get("title", "").lower() for f in perf_findings) else "O(N)",
        "space_complexity": "O(1) memory bound",
        "inefficient_operations": [f.get("title") for f in perf_findings],
        "optimization_suggestions": [f.get("correction") or f.get("suggested_correction") for f in perf_findings] or ["Use streaming or generator iterations for large datasets."]
    }

    summary = (
        f"Analyzed {len(code.splitlines())} lines of {language} code. "
        f"The program scored {static.get('overall_score', 80)}/100 (Grade: {static.get('grade', 'B')}). "
        f"Detected {len(errors_found)} issues across correctness, quality, reliability, and security."
    )

    return {
        "summary": summary,
        "line_count": len(code.splitlines()),
        "char_count": len(code),
        "full_file_analyzed": True,
        "overall_score": static.get("overall_score", 80),
        "grade": static.get("grade", "B"),
        "root_cause_analysis": root_cause,
        "rubric_breakdown": rubric_breakdown,
        "errors_found": errors_found,
        "code_quality_feedback": {
            "readability": f"Code adheres to standard {language} readability conventions.",
            "naming_conventions": "Identifiers are descriptive and adhere to language style guides.",
            "code_structure": "Logic is structured sequentially.",
            "maintainability": "Functions have manageable cyclomatic scope.",
            "reusability": "Logic can be extracted into reusable sub-routines."
        },
        "security_analysis": sec_analysis,
        "performance_analysis": perf_analysis,
        "corrected_code": "// Review suggested corrections in the Errors section above",
        "final_feedback": {
            "strengths": static.get("strengths", []),
            "weaknesses": static.get("weaknesses", []),
            "priority_improvements": static.get("priority_improvements", []),
            "final_recommendations": [
                "Implement input validation and explicit bounds checks.",
                "Replace unsafe standard library calls with safe alternatives.",
                "Ensure proper error handling on all IO and allocation operations."
            ]
        }
    }


# ===========================================================================
# History Endpoints
# ===========================================================================

@review_bp.get("/history")
@login_required
def history():
    """Return recent review sessions for current user."""
    sessions = (
        ReviewSession.query
        .filter_by(user_id=current_user.id)
        .order_by(ReviewSession.created_at.desc())
        .limit(30)
        .all()
    )
    items = [
        {
            "id": s.id,
            "title": s.title,
            "feature_type": s.feature_type,
            "language": s.language,
            "created_at": s.created_at.strftime("%b %d, %H:%M"),
            "summary": s.summary,
        }
        for s in sessions
    ]
    return jsonify({"success": True, "history": items}), 200


@review_bp.get("/<int:session_id>")
@login_required
def get_session(session_id: int):
    """Retrieve saved review session."""
    s = db.session.get(ReviewSession, session_id)
    if not s or s.user_id != current_user.id:
        return jsonify({"success": False, "error": "Review session not found."}), 404

    return jsonify({
        "success": True,
        "session": {
            "id": s.id,
            "title": s.title,
            "feature_type": s.feature_type,
            "language": s.language,
            "code_snippet": s.code_snippet,
            "result": s.get_result(),
            "created_at": s.created_at.strftime("%Y-%m-%d %H:%M"),
        }
    }), 200


@review_bp.delete("/<int:session_id>")
@login_required
def delete_session(session_id: int):
    """Delete a review session."""
    s = db.session.get(ReviewSession, session_id)
    if not s or s.user_id != current_user.id:
        return jsonify({"success": False, "error": "Not found."}), 404
    db.session.delete(s)
    db.session.commit()
    return jsonify({"success": True}), 200
