"""
app/services/language_detector.py
Multi-Signal Intelligent Language Detection and Validation Engine.
Detects programming language from file extensions and source code syntax patterns.
Validates language compatibility and alerts if selected language mismatches source code.
"""

import os
import re
import ast
from typing import Dict, Any, List, Optional, Tuple

SUPPORTED_LANGUAGES = ["Python", "C", "C++", "Java", "JavaScript", "HTML", "CSS", "PHP"]

# Canonical extension mappings
EXTENSIONS = {
    ".py": "Python",
    ".pyw": "Python",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".hpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".java": "Java",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "JavaScript",
    ".tsx": "JavaScript",
    ".html": "HTML",
    ".htm": "HTML",
    ".xhtml": "HTML",
    ".css": "CSS",
    ".scss": "CSS",
    ".php": "PHP",
    ".phtml": "PHP",
}

# Strong syntax signatures for language disambiguation
SYNTAX_SIGNATURES: Dict[str, List[Tuple[re.Pattern, float, str]]] = {
    "C": [
        (re.compile(r"#include\s*<(?:stdio|stdlib|string|unistd|fcntl|errno|ctype)\.h>", re.MULTILINE), 0.60, "c_stdio"),
        (re.compile(r"\bprintf\s*\(|\bscanf\s*\(|\bsprintf\s*\(", re.MULTILINE), 0.35, "printf_func"),
        (re.compile(r"\bint\s+main\s*\(\s*(?:void|int\s+argc\s*,\s*char\s*(?:\*\s*argv\[\]|\*\*\s*argv))?\s*\)", re.MULTILINE), 0.40, "c_main"),
        (re.compile(r"\b(?:malloc|calloc|realloc|free)\s*\(", re.MULTILINE), 0.30, "malloc_free"),
        (re.compile(r"typedef\s+struct\s+[a-zA-Z_]\w*\s*\{", re.MULTILINE), 0.35, "typedef_struct"),
    ],
    "C++": [
        (re.compile(r"#include\s*<(?:iostream|vector|string|memory|algorithm|map|utility|cmath|fstream|sstream)>", re.MULTILINE), 0.65, "cpp_header"),
        (re.compile(r"using\s+namespace\s+std\s*;", re.MULTILINE), 0.55, "using_std"),
        (re.compile(r"std::(?:cout|cin|cerr|endl|vector|string|make_unique|make_shared)", re.MULTILINE), 0.55, "std_namespace"),
        (re.compile(r"(?:std::)?cout\s*<<|(?:std::)?cin\s*>>", re.MULTILINE), 0.50, "cout_stream"),
        (re.compile(r"template\s*<\s*typename\s+\w+|\btemplate\s*<\s*class\s+\w+", re.MULTILINE), 0.40, "template_keyword"),
        (re.compile(r"\bnullptr\b", re.MULTILINE), 0.30, "nullptr"),
    ],
    "Java": [
        (re.compile(r"^\s*package\s+[a-zA-Z0-9_\.]+\s*;", re.MULTILINE), 0.45, "package_stmt"),
        (re.compile(r"public\s+static\s+void\s+main\s*\(\s*String\s*\[\s*\]", re.MULTILINE), 0.55, "java_main"),
        (re.compile(r"System\.(?:out|err)\.print(?:ln)?\(", re.MULTILINE), 0.45, "system_out"),
        (re.compile(r"(?:public|private|protected)\s+(?:final\s+|static\s+)*class\s+[A-Z]\w*", re.MULTILINE), 0.35, "java_class"),
        (re.compile(r"import\s+java\.[a-z0-9_\.]+\s*;", re.MULTILINE), 0.40, "import_java"),
        (re.compile(r"@Override\b", re.MULTILINE), 0.25, "override_annotation"),
    ],
    "Python": [
        (re.compile(r"^\s*def\s+[a-zA-Z_]\w*\s*\(", re.MULTILINE), 0.35, "def_keyword"),
        (re.compile(r"^\s*class\s+[a-zA-Z_]\w*\s*(?:\([^\)]*\))?\s*:", re.MULTILINE), 0.35, "class_colon"),
        (re.compile(r"^\s*(?:from\s+[a-zA-Z_]\w*\s+import|import\s+[a-zA-Z_]\w*)", re.MULTILINE), 0.30, "python_import"),
        (re.compile(r"\bself\.[a-zA-Z_]\w*", re.MULTILINE), 0.30, "self_keyword"),
        (re.compile(r"if\s+__name__\s*==\s*['\"]__main__['\"]:", re.MULTILINE), 0.45, "name_main"),
        (re.compile(r"^\s*elif\s+.*:", re.MULTILINE), 0.30, "elif_colon"),
        (re.compile(r"\bprint\s*\(", re.MULTILINE), 0.15, "print_call"),
    ],
    "JavaScript": [
        (re.compile(r"\b(?:const|let|var)\s+[a-zA-Z_$][0-9a-zA-Z_$]*\s*=", re.MULTILINE), 0.30, "js_var"),
        (re.compile(r"console\.(?:log|error|warn|info)\(", re.MULTILINE), 0.35, "console_log"),
        (re.compile(r"function\s*(?:[a-zA-Z_$][0-9a-zA-Z_$]*)?\s*\([^)]*\)\s*\{", re.MULTILINE), 0.30, "js_function"),
        (re.compile(r"\b(?:require|module\.exports|export\s+default)\b", re.MULTILINE), 0.35, "js_modules"),
        (re.compile(r"(?:=>|\bdocument\.getElementById|\bwindow\.)", re.MULTILINE), 0.30, "arrow_dom"),
    ],
    "PHP": [
        (re.compile(r"<\?php", re.MULTILINE), 0.70, "php_tag"),
        (re.compile(r"\$[a-zA-Z_\x7f-\xff][a-zA-Z0-9_\x7f-\xff]*", re.MULTILINE), 0.35, "php_var"),
        (re.compile(r"\becho\s+['\"$]", re.MULTILINE), 0.35, "php_echo"),
        (re.compile(r"->", re.MULTILINE), 0.20, "php_arrow"),
    ],
    "HTML": [
        (re.compile(r"<!DOCTYPE\s+html", re.IGNORECASE), 0.70, "html5_doctype"),
        (re.compile(r"<\/?(?:html|head|body|div|span|p|a|ul|li|table|form|input|button|h[1-6])\b", re.IGNORECASE), 0.50, "html_tags"),
        (re.compile(r"<link\s+rel=|<script\s+src=", re.IGNORECASE), 0.40, "html_links"),
    ],
    "CSS": [
        (re.compile(r"@(?:media|keyframes|import|font-face)\b", re.IGNORECASE), 0.55, "css_at_rule"),
        (re.compile(r"\{[\s\S]*?(?:color|background|margin|padding|border|display|flex|font-size|position|width|height)\s*:", re.MULTILINE), 0.50, "css_properties"),
        (re.compile(r"\.[a-zA-Z_-][a-zA-Z0-9_-]*\s*\{|#[a-zA-Z_-][a-zA-Z0-9_-]*\s*\{", re.MULTILINE), 0.40, "css_selectors"),
    ],
}

# Strong disqualifiers to prevent cross-language misattribution
DISQUALIFIERS: Dict[str, List[re.Pattern]] = {
    "Python": [
        re.compile(r"#include\s*<"),
        re.compile(r"\bpublic\s+class\b"),
        re.compile(r"\bstd::"),
        re.compile(r"\bSystem\.out\b"),
        re.compile(r"<\?php"),
        re.compile(r";\s*$"),  # trailing semicolons across multiple lines
    ],
    "C": [
        re.compile(r"\bstd::|\busing\s+namespace|\bcout\s*<<"),  # C++ signatures
        re.compile(r"\bpublic\s+class\b|\bSystem\.out\b"),     # Java signatures
        re.compile(r"^\s*def\s+\w+\(", re.MULTILINE),          # Python signatures
        re.compile(r"<\?php"),
    ],
    "Java": [
        re.compile(r"#include\s*<"),
        re.compile(r"^\s*def\s+\w+\(", re.MULTILINE),
        re.compile(r"<\?php"),
    ],
}


class LanguageDetector:
    @staticmethod
    def detect_language(code: str = "", filename: str = "") -> Tuple[str, float, str]:
        """
        Detects language from code patterns and/or filename extension.
        Returns (language, confidence, reason).
        """
        code = (code or "").strip()
        filename = (filename or "").strip()

        # 1. Extension check
        ext = os.path.splitext(filename)[1].lower() if filename else ""
        ext_match = EXTENSIONS.get(ext)

        scores: Dict[str, float] = {k: 0.0 for k in SUPPORTED_LANGUAGES}

        if ext_match and ext_match in scores:
            scores[ext_match] += 0.50

        # 2. Python AST check
        if code:
            try:
                tree = ast.parse(code)
                if len(tree.body) > 0:
                    has_real_nodes = any(
                        isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom, ast.For, ast.While, ast.If))
                        for node in ast.walk(tree)
                    )
                    scores["Python"] += 0.40 if has_real_nodes else 0.15
            except Exception:
                pass

        # 3. Syntax regexes
        if code:
            for lang, signatures in SYNTAX_SIGNATURES.items():
                for pattern, weight, _ in signatures:
                    if pattern.search(code):
                        scores[lang] += weight

            # 4. Disqualifier penalties
            for lang, disq_list in DISQUALIFIERS.items():
                for disq_pattern in disq_list:
                    if disq_pattern.search(code):
                        scores[lang] = max(0.0, scores[lang] - 0.70)

        # 5. C vs C++ special rule
        if scores["C++"] > 0.4:
            scores["C"] = max(0.0, scores["C"] - 0.4)

        best_lang = max(scores, key=scores.get)
        best_score = scores[best_lang]

        if best_score < 0.2:
            # Fallback to extension if valid, else default
            if ext_match:
                return ext_match, 0.5, f"Matched file extension '{ext}'"
            return "Python", 0.1, "Default fallback"

        confidence = min(0.99, round(best_score, 2))
        return best_lang, confidence, f"Matched {best_lang} syntax signatures (score {confidence})"

    @staticmethod
    def validate_language(code: str, selected_language: str) -> Tuple[bool, str, Optional[str]]:
        """
        Validates if selected_language matches source code.
        Returns (is_match, detected_language, warning_message).
        """
        code = (code or "").strip()
        if not code:
            return True, selected_language, None

        detected, conf, _ = LanguageDetector.detect_language(code=code)

        # Normalize comparison
        sel_norm = selected_language.strip().lower()
        det_norm = detected.strip().lower()

        # Handle C vs C++ tolerance
        if sel_norm in ("c", "c++") and det_norm in ("c", "c++"):
            return True, detected, None

        if sel_norm != det_norm and conf >= 0.40:
            warning = (
                f"Language Mismatch Detected: The source code contains distinct {detected} syntax, "
                f"but '{selected_language}' is currently selected. "
                f"Please switch the language selector to '{detected}' for an accurate code review."
            )
            return False, detected, warning

        return True, detected, None
