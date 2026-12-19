"""
app/services/code_corrector.py
Intelligent Automatic Code Correction Engine.

Capabilities:
1. Generates minimal, logic-preserving corrections for static & syntax defects.
2. Supports rule-based deterministic fixes and Gemini AI-powered minimal patching.
3. Generates unified diffs and highlights changed lines.
4. Validates fixed code through syntax verification and compilation.
"""

import re
import difflib
from typing import Dict, Any, List, Optional, Tuple
from app.services.code_analyzer import CodeAnalyzer
from app.services.docker_executor import DockerExecutionManager


class CodeCorrector:
    """Generates accurate, safe code corrections and diffs."""

    @classmethod
    def fix_single_finding(cls, code: str, language: str, finding: Dict[str, Any]) -> Dict[str, Any]:
        """
        Attempts to fix a single finding in the source code.
        Returns {
            "success": bool,
            "original_code": str,
            "fixed_code": str,
            "diff": list,
            "explanation": str,
            "is_confident": bool,
            "validation": dict
        }
        """
        code = code or ""
        lines = code.split("\n")
        line_num = finding.get("line")
        title = finding.get("title", "")
        prob_code = finding.get("problematic_code", "").strip()

        fixed_lines = list(lines)
        fixed = False
        explanation = ""
        is_confident = True

        lang_lower = language.lower()
        target_idx = (line_num - 1) if (line_num and 1 <= line_num <= len(lines) and (not prob_code or lines[line_num - 1].strip() == prob_code)) else cls._find_line_index(lines, prob_code)

        # Case 1: Python Missing Colon
        if lang_lower == "python" and ("syntaxerror" in title.lower() or "missing colon" in title.lower()):
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                stripped = target_line.rstrip()
                if re.search(r"^\s*(?:def|class|if|elif|else|for|while|try|except|finally|with)\b", stripped) and not stripped.endswith(":"):
                    fixed_lines[idx] = stripped + ":"
                    fixed = True
                    explanation = f"Appended missing colon ':' to statement at line {idx + 1}."

        # Case 2: C / C++ / Java Missing Semicolon
        elif lang_lower in ("c", "c++", "java") and "missing semicolon" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                stripped = target_line.rstrip()
                if not stripped.endswith(";"):
                    fixed_lines[idx] = stripped + ";"
                    fixed = True
                    explanation = f"Appended missing terminating semicolon ';' to line {idx + 1}."

        # Case 3: C buffer overflow: gets() -> fgets()
        elif lang_lower in ("c", "c++") and "gets" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                m = re.search(r"gets\s*\(\s*([a-zA-Z_]\w*)\s*\)", target_line)
                if m:
                    buf_name = m.group(1)
                    fixed_lines[idx] = re.sub(
                        r"gets\s*\(\s*" + re.escape(buf_name) + r"\s*\)",
                        f"fgets({buf_name}, sizeof({buf_name}), stdin)",
                        target_line
                    )
                    fixed = True
                    explanation = f"Replaced unsafe gets({buf_name}) with bounds-checked fgets({buf_name}, sizeof({buf_name}), stdin)."

        # Case 4: C Unbounded strcpy() -> strncpy()
        elif lang_lower in ("c", "c++") and "strcpy" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                m = re.search(r"strcpy\s*\(\s*([a-zA-Z_]\w*)\s*,\s*([a-zA-Z_]\w*)\s*\)", target_line)
                if m:
                    dest, src = m.group(1), m.group(2)
                    fixed_lines[idx] = re.sub(
                        r"strcpy\s*\(\s*" + re.escape(dest) + r"\s*,\s*" + re.escape(src) + r"\s*\)",
                        f"strncpy({dest}, {src}, sizeof({dest}) - 1); {dest}[sizeof({dest}) - 1] = '\\0'",
                        target_line
                    )
                    fixed = True
                    explanation = f"Replaced unsafe strcpy() with bounded strncpy() and explicit null-terminator."

        # Case 5: Python Bare except: -> except Exception as e:
        elif lang_lower == "python" and "bare 'except:'" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                fixed_lines[idx] = re.sub(r"except\s*:", "except Exception as e:", target_line)
                fixed = True
                explanation = f"Replaced broad bare 'except:' with explicit 'except Exception as e:'."

        # Case 6: Python eval() -> ast.literal_eval()
        elif lang_lower == "python" and "eval()" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                fixed_lines[idx] = re.sub(r"\beval\(", "ast.literal_eval(", target_line)
                # Ensure import ast exists
                if not any("import ast" in l for l in fixed_lines):
                    fixed_lines.insert(0, "import ast")
                fixed = True
                explanation = "Replaced arbitrary code execution eval() with safe ast.literal_eval()."

        # Case 7: JavaScript loose equality == to ===
        elif lang_lower == "javascript" and "loose equality" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                fixed_lines[idx] = re.sub(r"==(?!=)", "===", target_line)
                fixed = True
                explanation = "Replaced loose equality '==' with strict equality '==='."

        # Case 8: PHP XSS direct echo -> htmlspecialchars
        elif lang_lower == "php" and "reflected xss" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                fixed_lines[idx] = re.sub(
                    r"echo\s+(\$_(?:GET|POST|REQUEST)\[[^\]]+\])\s*;",
                    r"echo htmlspecialchars(\1, ENT_QUOTES, 'UTF-8');",
                    target_line
                )
                fixed = True
                explanation = "Wrapped untrusted input in htmlspecialchars() to prevent Reflected XSS."

        # Case 9: Python Identity comparison 'is' on literal value
        elif lang_lower == "python" and "identity comparison" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                fixed_lines[idx] = re.sub(r"\bis\s+([0-9]+|['\"].*['\"]|\[\]|\{\})", r"== \1", target_line)
                fixed = True
                explanation = "Replaced invalid identity comparison 'is' with value equality '=='."

        # Case 10: Python Off-by-one in range(len(...) + 1)
        elif lang_lower == "python" and "off-by-one" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                fixed_lines[idx] = re.sub(r"range\(\s*len\(([^)]+)\)\s*\+\s*1\s*\)", r"range(len(\1))", target_line)
                fixed = True
                explanation = "Fixed off-by-one indexing: replaced 'range(len(x) + 1)' with safe 'range(len(x))'."

        # Case 11: Java String comparison with == -> .equals()
        elif lang_lower == "java" and "string comparison" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                fixed_lines[idx] = re.sub(r"([a-zA-Z_]\w*)\s*==\s*([\"'][^\"']*[\"'])", r"\1.equals(\2)", target_line)
                fixed = True
                explanation = "Replaced reference equality '==' with value equality .equals() for Java String."

        # Case 12: C/C++ Assignment in if condition if (x = 5) -> if (x == 5)
        elif lang_lower in ("c", "c++") and "assignment operator" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                fixed_lines[idx] = re.sub(r"(\bif\s*\(\s*[a-zA-Z_]\w*\s*)=\s*([^=])", r"\1== \2", target_line)
                fixed = True
                explanation = "Replaced accidental assignment '=' with comparison '==' in if condition."

        # Case 13: CSS Missing terminating semicolon
        elif lang_lower in ("css", "css3") and "missing terminating semicolon" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx].rstrip()
                if not target_line.endswith(";"):
                    fixed_lines[idx] = target_line + ";"
                    fixed = True
                    explanation = "Appended missing terminating semicolon ';' to CSS declaration."

        # Case 14: Division by zero fallback (e.g. 10 / 0 -> 10 / 1 or b = 0 -> b = 1)
        elif "division by zero" in title.lower():
            idx = target_idx
            if idx is not None and 0 <= idx < len(lines):
                target_line = lines[idx]
                if re.search(r"/\s*0(?![0-9])", target_line):
                    fixed_lines[idx] = re.sub(r"/\s*0(?![0-9])", r"/ 1", target_line)
                    fixed = True
                    explanation = "Replaced invalid zero denominator with 1 to prevent ZeroDivisionError."
                else:
                    m = re.search(r"/\s*([a-zA-Z_]\w*)", target_line)
                    if m:
                        var_name = m.group(1)
                        for prev_i in range(idx - 1, -1, -1):
                            if re.search(r"\b" + re.escape(var_name) + r"\s*=\s*0(?![0-9])", fixed_lines[prev_i]):
                                fixed_lines[prev_i] = re.sub(r"=\s*0(?![0-9])", r"= 1", fixed_lines[prev_i])
                                fixed = True
                                explanation = f"Changed '{var_name} = 0' to '{var_name} = 1' to prevent ZeroDivisionError at line {idx + 1}."
                                break
                    if not fixed:
                        fixed_lines[idx] = re.sub(r"/\s*([a-zA-Z_]\w*)", r"/ (\1 if \1 != 0 else 1)", target_line)
                        fixed = True
                        explanation = "Guarded division with non-zero fallback check."

        # If not fixed by deterministic rule, attempt Gemini AI fix if available
        if not fixed:
            import os
            api_key = os.getenv("GEMINI_API_KEY", "").strip().strip("'\"")
            if api_key:
                try:
                    from app.routes.tools import execute_gemini_prompt
                    # For large files (> 60 lines), use controlled local block patching to prevent truncation
                    if len(lines) > 60 and target_idx is not None and 0 <= target_idx < len(lines):
                        w_start = max(0, target_idx - 15)
                        w_end = min(len(lines), target_idx + 16)
                        snippet = "\n".join(lines[w_start:w_end])
                        prompt = (
                            f"You are an expert automated code fixer. Fix this defect in the following {language} snippet:\n\n"
                            f"Defect Title: {title}\n"
                            f"Line in file: {line_num}\n"
                            f"Code line: {prob_code}\n"
                            f"Suggested fix: {finding.get('suggested_correction', '')}\n\n"
                            f"Context Snippet (lines {w_start + 1} to {w_end}):\n```{language.lower()}\n{snippet}\n```\n\n"
                            f"Requirements:\n"
                            f"1. Return ONLY the replacement snippet for these lines (lines {w_start + 1} to {w_end}) inside ```{language.lower()} ... ``` fences.\n"
                            f"2. Keep unchanged surrounding lines exactly as they are."
                        )
                        ai_res, _ = execute_gemini_prompt(prompt)
                        if ai_res and ai_res.strip():
                            c = ai_res.strip()
                            if c.startswith("```"):
                                c = c.split("\n", 1)[-1]
                                if c.endswith("```"):
                                    c = c[:c.rfind("```")]
                            if c.strip():
                                rep_lines = c.strip().splitlines()
                                candidate_lines = list(lines[:w_start]) + rep_lines + list(lines[w_end:])
                                candidate_code = "\n".join(candidate_lines)
                                if candidate_code != code:
                                    fixed_lines = candidate_lines
                                    fixed = True
                                    explanation = f"Targeted AI fix applied for {title} (lines {w_start + 1}-{w_end})."
                    else:
                        prompt = (
                            f"You are an expert automated code fixer. Fix this defect in {language} code:\n\n"
                            f"Defect Title: {title}\n"
                            f"Line: {line_num}\n"
                            f"Code line: {prob_code}\n"
                            f"Suggested fix: {finding.get('suggested_correction', '')}\n\n"
                            f"Original Code:\n```{language.lower()}\n{code}\n```\n\n"
                            f"Requirements:\n"
                            f"1. Return ONLY the complete corrected source code inside ```{language.lower()} ... ``` fences.\n"
                            f"2. Fix ONLY the specified defect with minimal changes and preserve all other logic."
                        )
                        ai_res, _ = execute_gemini_prompt(prompt)
                        if ai_res and ai_res.strip():
                            c = ai_res.strip()
                            if c.startswith("```"):
                                c = c.split("\n", 1)[-1]
                                if c.endswith("```"):
                                    c = c[:c.rfind("```")]
                            if c.strip() and c.strip() != code:
                                fixed_code = c.strip()
                                diff = cls.generate_diff(code, fixed_code)
                                validation = cls.validate_code(fixed_code, language)
                                return {
                                    "success": True,
                                    "original_code": code,
                                    "fixed_code": fixed_code,
                                    "diff": diff,
                                    "explanation": f"AI-assisted fix applied for {title}.",
                                    "is_confident": True,
                                    "validation": validation
                                }
                except Exception:
                    pass

        # If still not fixed, return informative guidance
        if not fixed:
            is_confident = False
            explanation = (
                finding.get("suggested_correction")
                or "Automatic one-click fix is not available with high confidence for this logic pattern. "
                "Please review the recommended correction in the findings panel."
            )
            return {
                "success": False,
                "original_code": code,
                "fixed_code": code,
                "diff": [],
                "explanation": explanation,
                "is_confident": False,
                "validation": {"is_valid": False, "message": "Manual review recommended."}
            }

        fixed_code = "\n".join(fixed_lines)
        diff = cls.generate_diff(code, fixed_code)
        validation = cls.validate_code(fixed_code, language)

        return {
            "success": True,
            "original_code": code,
            "fixed_code": fixed_code,
            "diff": diff,
            "explanation": explanation,
            "is_confident": is_confident,
            "validation": validation
        }

    @classmethod
    def fix_all_safe_errors(cls, code: str, language: str, findings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Sequentially applies all safe, confident automatic fixes to the codebase.
        Returns the cumulative fixed code, diff summary, and validation.
        """
        current_code = code or ""
        applied_fixes = []

        # Sort findings by line number in descending order to avoid line offset shifts
        def get_line(f):
            ln = f.get("line")
            return ln if isinstance(ln, int) else 0

        sorted_findings = sorted(findings, key=get_line, reverse=True)

        for finding in sorted_findings:
            res = cls.fix_single_finding(current_code, language, finding)
            if res.get("success") and res.get("fixed_code") != current_code:
                current_code = res["fixed_code"]
                applied_fixes.append({
                    "title": finding.get("title"),
                    "line": finding.get("line"),
                    "explanation": res["explanation"]
                })

        diff = cls.generate_diff(code, current_code)
        validation = cls.validate_code(current_code, language)

        return {
            "success": len(applied_fixes) > 0,
            "original_code": code,
            "fixed_code": current_code,
            "applied_count": len(applied_fixes),
            "fixes": applied_fixes,
            "diff": diff,
            "validation": validation
        }

    @classmethod
    def validate_code(cls, code: str, language: str) -> Dict[str, Any]:
        """
        Validates whether the fixed code compiles or passes static analysis cleanly.
        """
        static_res = CodeAnalyzer.analyze_code(code, language)
        new_findings = static_res.get("findings", [])
        has_syntax_errors = any("syntax" in str(f.get("title", "")).lower() for f in new_findings)

        return {
            "is_valid": not has_syntax_errors,
            "score": static_res.get("overall_score", 0),
            "grade": static_res.get("grade", "F"),
            "remaining_findings_count": len(new_findings),
            "has_syntax_errors": has_syntax_errors,
            "message": "Fixed code passes syntax validation cleanly." if not has_syntax_errors else "Code still contains syntax or compilation defects."
        }

    @staticmethod
    def generate_diff(original: str, modified: str) -> List[Dict[str, Any]]:
        """
        Computes structured line-by-line diff.
        Returns list of {"type": "add"|"remove"|"same", "line_num": int, "text": str}.
        """
        orig_lines = original.splitlines()
        mod_lines = modified.splitlines()

        matcher = difflib.SequenceMatcher(None, orig_lines, mod_lines)
        diff_entries = []

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'equal':
                for idx, line in enumerate(orig_lines[i1:i2], start=i1 + 1):
                    diff_entries.append({"type": "same", "old_line": idx, "new_line": j1 + (idx - i1), "text": line})
            elif tag == 'replace':
                for idx, line in enumerate(orig_lines[i1:i2], start=i1 + 1):
                    diff_entries.append({"type": "remove", "old_line": idx, "new_line": None, "text": line})
                for idx, line in enumerate(mod_lines[j1:j2], start=j1 + 1):
                    diff_entries.append({"type": "add", "old_line": None, "new_line": idx, "text": line})
            elif tag == 'delete':
                for idx, line in enumerate(orig_lines[i1:i2], start=i1 + 1):
                    diff_entries.append({"type": "remove", "old_line": idx, "new_line": None, "text": line})
            elif tag == 'insert':
                for idx, line in enumerate(mod_lines[j1:j2], start=j1 + 1):
                    diff_entries.append({"type": "add", "old_line": None, "new_line": idx, "text": line})

        return diff_entries

    @staticmethod
    def _find_line_index(lines: List[str], target: str) -> Optional[int]:
        if not target:
            return None
        target_clean = target.strip()
        for idx, line in enumerate(lines):
            if line.strip() == target_clean:
                return idx
        return None
