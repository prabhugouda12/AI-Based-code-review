"""
app/services/compiler_finder.py
Intelligent Toolchain & Runtime Locator for AI CodeReview Pro.

Searches:
1. System PATH via shutil.which
2. Windows standard installation locations (MinGW, CodeBlocks, MSYS2, Oracle Java, Node.js tools)
3. Virtual environment and portable binaries
"""

import os
import sys
import shutil
import subprocess
from html.parser import HTMLParser
from typing import Optional, Tuple, Dict, Any, List

KNOWN_PATHS = {
    "gcc": [
        r"C:\Program Files\CodeBlocks\MinGW\bin\gcc.exe",
        r"C:\msys64\ucrt64\bin\gcc.exe",
        r"C:\msys64\mingw64\bin\gcc.exe",
        r"C:\msys64\usr\bin\gcc.exe",
        r"C:\MinGW\bin\gcc.exe",
    ],
    "g++": [
        r"C:\Program Files\CodeBlocks\MinGW\bin\g++.exe",
        r"C:\msys64\ucrt64\bin\g++.exe",
        r"C:\msys64\mingw64\bin\g++.exe",
        r"C:\msys64\usr\bin\g++.exe",
        r"C:\MinGW\bin\g++.exe",
    ],
    "node": [
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "tools", "nodejs", "node.exe")),
        r"C:\Program Files\nodejs\node.exe",
        r"C:\Program Files (x86)\nodejs\node.exe",
        os.path.expandvars(r"%APPDATA%\npm\node.cmd"),
    ],
    "javac": [
        r"C:\Program Files\Common Files\Oracle\Java\javapath\javac.exe",
        r"C:\Program Files\Java\jdk-25\bin\javac.exe",
        r"C:\Program Files\Java\jdk-21\bin\javac.exe",
        r"C:\Program Files\Java\jdk-17\bin\javac.exe",
    ],
    "java": [
        r"C:\Program Files\Common Files\Oracle\Java\javapath\java.exe",
        r"C:\Program Files\Java\jdk-25\bin\java.exe",
        r"C:\Program Files\Java\jdk-21\bin\java.exe",
        r"C:\Program Files\Java\jdk-17\bin\java.exe",
    ],
    "python": [
        sys.executable,
        shutil.which("python") or sys.executable,
    ]
}


def resolve_binary(name: str) -> Optional[str]:
    """Finds the actual executable path for a compiler or runtime."""
    if not name:
        return None

    # Check direct executable file
    if os.path.isabs(name) and os.path.isfile(name):
        return name

    # Check PATH
    found = shutil.which(name)
    if found:
        return found

    # Check known paths
    key = os.path.basename(name).lower().replace(".exe", "")
    for candidate in KNOWN_PATHS.get(key, []):
        if candidate and os.path.isfile(candidate):
            return candidate

    return None


def get_tool_version(binary_path: str) -> str:
    """Executes the binary to get its actual version string."""
    if not binary_path or not os.path.isfile(binary_path):
        return "Unknown"
    flag = "-version" if ("java" in binary_path.lower()) else "--version"
    try:
        res = subprocess.run([binary_path, flag], capture_output=True, text=True, timeout=5)
        out = (res.stdout.strip() or res.stderr.strip()).splitlines()
        return out[0] if out else "Unknown"
    except Exception as e:
        return f"Version check error: {e}"


class SimpleHTMLValidator(HTMLParser):
    """Real HTML5 syntax and DOM structural validator."""
    VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self):
        super().__init__()
        self.tags_stack = []
        self.tag_count = 0
        self.errors = []
        self.ids_seen = set()

    def handle_starttag(self, tag, attrs):
        self.tag_count += 1
        line, col = self.getpos()
        for attr, val in attrs:
            if attr.lower() == "id":
                if val in self.ids_seen:
                    self.errors.append({
                        "line": line,
                        "col": col,
                        "message": f"Duplicate ID attribute '{val}' found. Element IDs must be unique.",
                        "severity": "HIGH"
                    })
                else:
                    self.ids_seen.add(val)
        if tag.lower() not in self.VOID_TAGS:
            self.tags_stack.append((tag.lower(), line, col))

    def handle_endtag(self, tag):
        tag_lower = tag.lower()
        if tag_lower in self.VOID_TAGS:
            return
        if not self.tags_stack:
            line, col = self.getpos()
            self.errors.append({
                "line": line,
                "col": col,
                "message": f"Stray closing tag </{tag}> with no matching open tag.",
                "severity": "CRITICAL"
            })
            return
        open_tag, o_line, o_col = self.tags_stack.pop()
        if open_tag != tag_lower:
            line, col = self.getpos()
            self.errors.append({
                "line": line,
                "col": col,
                "message": f"Mismatched closing tag </{tag}>. Expected </{open_tag}> (opened at line {o_line}).",
                "severity": "CRITICAL"
            })

    def finish(self):
        for open_tag, o_line, o_col in reversed(self.tags_stack):
            self.errors.append({
                "line": o_line,
                "col": o_col,
                "message": f"Unclosed tag <{open_tag}> opened at line {o_line} was never closed.",
                "severity": "CRITICAL"
            })


def validate_html_code(code: str) -> Dict[str, Any]:
    """Validates HTML markup and returns detailed structural diagnostics."""
    parser = SimpleHTMLValidator()
    try:
        parser.feed(code)
        parser.finish()
    except Exception as e:
        return {
            "valid": False,
            "errors": [{"line": 1, "col": 1, "message": f"HTML parser exception: {e}", "severity": "CRITICAL"}],
            "tag_count": parser.tag_count,
            "dom_elements": parser.tag_count
        }

    return {
        "valid": len(parser.errors) == 0,
        "errors": parser.errors,
        "tag_count": parser.tag_count,
        "dom_elements": parser.tag_count
    }


def validate_css_code(code: str) -> Dict[str, Any]:
    """Validates CSS rules, braces balance, and declaration syntax."""
    errors = []
    lines = code.splitlines()
    brace_depth = 0
    rule_count = 0

    for idx, line in enumerate(lines, 1):
        clean = line.strip()
        if not clean or clean.startswith("/*"):
            continue

        for char in clean:
            if char == "{":
                brace_depth += 1
                rule_count += 1
            elif char == "}":
                brace_depth -= 1
                if brace_depth < 0:
                    errors.append({
                        "line": idx,
                        "col": clean.find("}") + 1,
                        "message": "Unmatched closing brace '}' in CSS rule.",
                        "severity": "CRITICAL"
                    })
                    brace_depth = 0

        # Inside rule checking: missing semicolons on properties
        if brace_depth > 0 and ":" in clean and not clean.endswith("{") and not clean.endswith(";") and not clean.endswith("}"):
            if not clean.endswith(",") and not clean.startswith("/*"):
                errors.append({
                    "line": idx,
                    "col": len(clean),
                    "message": "Missing terminating semicolon ';' in CSS declaration.",
                    "severity": "HIGH"
                })

    if brace_depth > 0:
        errors.append({
            "line": len(lines),
            "col": 1,
            "message": f"Unclosed CSS block: {brace_depth} closing brace(s) '}}' missing.",
            "severity": "CRITICAL"
        })

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "rules_count": rule_count
    }
