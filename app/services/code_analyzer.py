"""
app/services/code_analyzer.py
Multi-Language 5-Stage Error Detection Pipeline & Transparent 100-Point Scoring Engine.
Supports: Python, C, C++, Java, JavaScript, TypeScript, C#, Go, Rust, Ruby, PHP, HTML5, CSS3.

5-Stage Pipeline Architecture:
- Stage 1: Syntax checking (brackets, semicolons, indentation, keywords, expressions, imports, parser errors).
- Stage 2: Semantic checking (undefined variables/functions, type errors, invalid args, return statements, scope).
- Stage 3: Logical error detection (incorrect conditions, loop bounds, infinite loops, calculations, unreachable code).
- Stage 4: Runtime and reliability analysis (null/uninitialized values, division by zero, exceptions, unsafe input, resource leaks).
- Stage 5: Security analysis (SQL injection, command injection, unsafe input, hardcoded credentials, dangerous functions).

Debugging Intelligence:
- Identifies earliest likely root cause.
- Identifies and explains cascading consequence errors.
- Prioritizes errors that prevent compilation/execution.
- Computes correct fixing order (Fix Priority #1, #2, etc.).

Transparent 100-Point Scoring Rubric:
- Correctness and logic: 30 marks
- Code quality and maintainability: 20 marks
- Reliability and error handling: 15 marks
- Security: 20 marks
- Performance and optimization: 15 marks
- Total: 100 marks
"""

import ast
import re
import os
import sys
import builtins
import subprocess
import tempfile
from typing import Dict, Any, List, Optional, Tuple, Set


class CodeAnalyzer:
    """
    Production-grade multi-language static analyzer and 100-point rubric scoring engine.
    Implements 5-stage error detection, root-cause prioritization, and transparent deduction explanations.
    """

    @classmethod
    def analyze_code(cls, code: str, language: str) -> Dict[str, Any]:
        """
        Executes multi-stage static analysis, identifies exact errors line-by-line,
        determines root causes and cascading consequences, and calculates the 100-point rubric score.
        """
        code = (code or "").rstrip()
        lang = (language or "Python").strip().lower()

        findings: List[Dict[str, Any]] = []

        if not code.strip():
            return cls._empty_code_response(language)

        # 1. Run Language-Specific Analyzers across all 5 stages
        if lang == "python":
            findings.extend(cls._analyze_python(code))
        elif lang in ("c", "c++"):
            findings.extend(cls._analyze_c_cpp(code, is_cpp=(lang == "c++")))
        elif lang == "java":
            findings.extend(cls._analyze_java(code))
        elif lang in ("javascript", "js", "typescript", "ts"):
            findings.extend(cls._analyze_javascript(code))
        elif lang in ("c#", "csharp", "cs"):
            findings.extend(cls._analyze_csharp(code))
        elif lang in ("go", "golang"):
            findings.extend(cls._analyze_go(code))
        elif lang == "rust":
            findings.extend(cls._analyze_rust(code))
        elif lang == "ruby":
            findings.extend(cls._analyze_ruby(code))
        elif lang == "php":
            findings.extend(cls._analyze_php(code))
        elif lang in ("html", "htm", "html5"):
            findings.extend(cls._analyze_html(code))
        elif lang in ("css", "css3"):
            findings.extend(cls._analyze_css(code))

        # 2. Generic Multi-Language Analysis (hardcoded credentials, nested loops, etc.)
        findings.extend(cls._analyze_generic(code, lang))

        # 3. Compiler Diagnostics Integration (GCC/javac where available)
        compiler_findings = cls._check_real_compiler_diagnostics(code, lang)
        # Merge compiler findings without duplicate line/msg collisions
        for cf in compiler_findings:
            if not any(f.get("line") == cf.get("line") and f.get("layer") == "Syntax" for f in findings):
                findings.insert(0, cf)

        # 4. Debugging Intelligence: Root Cause & Cascading Consequence Analysis
        root_cause_analysis, ordered_findings = cls._analyze_root_causes_and_cascades(findings, code, language)

        # 5. Transparent 100-Point Rubric Calculation
        rubric_result = cls._calculate_rubric(code, ordered_findings, language, root_cause_analysis)

        return rubric_result

    # =========================================================================
    # STAGE 1-5: PYTHON ANALYZER
    # =========================================================================
    @classmethod
    def _analyze_python(cls, code: str) -> List[Dict[str, Any]]:
        findings = []
        lines = code.split("\n")

        # 1. STAGE 1: Syntax Analysis (AST Parser & Tokenizer)
        tree = None
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            line_no = e.lineno or 1
            col_no = e.offset or 1
            bad_line = lines[line_no - 1] if 0 <= line_no - 1 < len(lines) else ""
            err_msg = e.msg or "invalid syntax"

            # Teacher-guided diagnosis
            explanation = f"Python was expecting valid syntax, but found '{bad_line.strip()}' at line {line_no}. Check for missing colons ':', unmatched quotes, or unclosed brackets."
            correction = "Ensure statements like if/for/def end with a colon ':', and all brackets and parentheses are balanced."
            if "expected ':'" in err_msg.lower() or not bad_line.rstrip().endswith(":"):
                if re.search(r"^\s*(?:def|class|if|elif|else|for|while|try|except|finally|with)\b", bad_line):
                    correction = f"Add a colon ':' at the end of the line: '{bad_line.rstrip()}:'"
                    explanation = "Compound statements in Python (def, if, for, while, etc.) must always end with a colon ':' to introduce the indented block."

            findings.append({
                "title": f"SyntaxError: {err_msg}",
                "stage": "Stage 1: Syntax checking",
                "layer": "Syntax",
                "severity": "CRITICAL",
                "line": line_no,
                "column": col_no,
                "problem": f"Syntax error in Python code: {err_msg}",
                "location": f"Line {line_no}, Column {col_no}",
                "problematic_code": bad_line.strip(),
                "reason": f"Violates Python grammar rules: {err_msg}.",
                "impact": "Prevents Python interpreter compilation. The program terminates immediately without executing any instructions.",
                "correction": correction,
                "example": f"# Correct syntax:\n{bad_line.rstrip()}:" if ":" not in bad_line else "# Check syntax punctuation",
                "teacher_explanation": explanation,
                "confirmed_error": True,
                "why_it_is_a_problem": f"Violates Python grammar rules: {err_msg}.",
                "how_it_affects_execution": "Prevents Python interpreter compilation. The script halts before executing any code.",
                "suggested_correction": correction,
                "explanation": explanation
            })

            findings.append({
                "title": "Compilation Blocker: Bytecode Generation Aborted",
                "stage": "Stage 1: Syntax checking",
                "layer": "Syntax",
                "severity": "CRITICAL",
                "line": line_no,
                "column": col_no,
                "problem": "Execution cannot start because the source file failed syntax compilation.",
                "location": f"Line {line_no}, Column {col_no}",
                "problematic_code": bad_line.strip(),
                "reason": "Python must parse and compile the entire source file into bytecode before executing any line.",
                "impact": "No statements or functions can be evaluated until the syntax error is corrected.",
                "correction": "Correct the syntax error on line " + str(line_no) + " and re-run.",
                "example": "Fix line " + str(line_no) + " first.",
                "teacher_explanation": "Think of syntax like spelling and grammar rules in human language: if a sentence has broken grammar, the computer cannot understand what instruction to perform next.",
                "confirmed_error": True,
                "why_it_is_a_problem": "Syntax errors preclude bytecode generation.",
                "how_it_affects_execution": "The runtime engine cannot instantiate the module.",
                "suggested_correction": "Resolve all syntax errors to allow module compilation.",
                "explanation": "Compilation must succeed before any runtime logic can execute."
            })

            # Check for regex-based issues in remaining lines
            cls._scan_python_regex_fallback(lines, findings)
            return findings

        # When AST is successfully parsed:
        # 2. Scope & Symbol Analysis for STAGE 2: Semantic (Undefined variables & functions)
        builtin_names = set(dir(builtins))
        module_scope = set(builtin_names)
        module_scope.update(["self", "cls", "__name__", "__file__", "__doc__", "__package__", "__spec__", "__annotations__"])

        for node in ast.iter_child_nodes(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                module_scope.add(node.name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    module_scope.add(alias.asname or alias.name)
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    module_scope.add(alias.asname or alias.name)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        module_scope.add(target.id)

        # STAGE 3: Logical - Unreachable Code Check
        cls._check_unreachable_python_code(tree, lines, findings)

        # AST Visitor for Stage 2, 3, 4, 5 checks
        class PythonDeepVisitor(ast.NodeVisitor):
            def __init__(self):
                self.scope_stack = [set(module_scope)]
                self.zero_vars: Set[str] = set()
                self.in_loop = 0
                self.defined_funcs: Dict[str, int] = {}  # name -> num_args

            def visit_FunctionDef(self, node):
                self.defined_funcs[node.name] = len(node.args.args)
                local_scope = set(self.scope_stack[-1])
                local_scope.add(node.name)
                for arg in node.args.args:
                    local_scope.add(arg.arg)
                for arg in node.args.kwonlyargs:
                    local_scope.add(arg.arg)
                if node.args.vararg:
                    local_scope.add(node.args.vararg.arg)
                if node.args.kwarg:
                    local_scope.add(node.args.kwarg.arg)

                # Stage 3: Logical - Mutable default parameter
                for default in node.args.defaults + node.args.kw_defaults:
                    if default and isinstance(default, (ast.List, ast.Dict, ast.Set)):
                        ln = getattr(default, "lineno", node.lineno)
                        col = getattr(default, "col_offset", 0) + 1
                        findings.append({
                            "title": "Logical Defect: Mutable Default Parameter in Function Definition",
                            "stage": "Stage 3: Logical error detection",
                            "layer": "Logical",
                            "severity": "HIGH",
                            "line": ln,
                            "column": col,
                            "problem": f"Default parameter in function '{node.name}' uses a mutable container (list/dict/set).",
                            "location": f"Line {ln}, Column {col}",
                            "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                            "reason": "In Python, default arguments are evaluated once when the function is defined, not each time it is called.",
                            "impact": "Modifications to this container persist across calls, causing mysterious shared state bugs.",
                            "correction": "Use None as the default argument, and initialize the container inside the function body.",
                            "example": f"def {node.name}(items=None):\n    if items is None:\n        items = []",
                            "teacher_explanation": "Think of a default argument like a single shared box created once. If one function call puts something in the box, the next call will see that item! Using None creates a fresh new box each time.",
                            "confirmed_error": True,
                            "why_it_is_a_problem": "Default parameter objects are instantiated once and shared across invocations.",
                            "how_it_affects_execution": "Modifications mutate the shared object across calls.",
                            "suggested_correction": "Use param=None and initialize inside the function.",
                            "explanation": "Python default parameter expressions are evaluated once at definition time."
                        })

                self.scope_stack.append(local_scope)
                self.generic_visit(node)
                self.scope_stack.pop()

            def visit_AsyncFunctionDef(self, node):
                self.visit_FunctionDef(node)

            def visit_ClassDef(self, node):
                self.scope_stack[-1].add(node.name)
                class_scope = set(self.scope_stack[-1])
                self.scope_stack.append(class_scope)
                self.generic_visit(node)
                self.scope_stack.pop()

            def visit_Assign(self, node):
                is_zero = isinstance(node.value, ast.Constant) and node.value.value == 0
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        self.scope_stack[-1].add(target.id)
                        if is_zero:
                            self.zero_vars.add(target.id)
                        elif target.id in self.zero_vars:
                            self.zero_vars.remove(target.id)
                    elif isinstance(target, (ast.Tuple, ast.List)):
                        for elt in target.elts:
                            if isinstance(elt, ast.Name):
                                self.scope_stack[-1].add(elt.id)
                self.generic_visit(node)

            def visit_For(self, node):
                if isinstance(node.target, ast.Name):
                    self.scope_stack[-1].add(node.target.id)
                self.in_loop += 1
                self.generic_visit(node)
                self.in_loop -= 1

            def visit_While(self, node):
                # Stage 3: Logical - Infinite loop
                if isinstance(node.test, ast.Constant) and node.test.value in (True, 1):
                    has_exit = any(
                        isinstance(n, (ast.Break, ast.Return, ast.Raise))
                        for n in ast.walk(node)
                    )
                    if not has_exit:
                        ln = getattr(node, "lineno", 1)
                        col = getattr(node, "col_offset", 0) + 1
                        findings.append({
                            "title": "Logical Defect: Infinite Loop Without Exit Condition",
                            "stage": "Stage 3: Logical error detection",
                            "layer": "Logical",
                            "severity": "CRITICAL",
                            "line": ln,
                            "column": col,
                            "problem": "The while loop condition is permanently True, and the body contains no break or return.",
                            "location": f"Line {ln}, Column {col}",
                            "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "while True:",
                            "reason": "The loop has no termination condition, meaning it can never exit.",
                            "impact": "Causes the program to freeze indefinitely, consuming 100% CPU on the core until force-terminated.",
                            "correction": "Add a termination check with a 'break' statement or increment a counter with an upper bound.",
                            "example": "while True:\n    # ... work ...\n    if done:\n        break",
                            "teacher_explanation": "A loop is like running laps around a track: if nobody blows the whistle (break statement) and there's no finish line, the runner runs forever until collapsing from exhaustion!",
                            "confirmed_error": True,
                            "why_it_is_a_problem": "Loop condition evaluates to True permanently with no exit.",
                            "how_it_affects_execution": "Hangs process indefinitely consuming 100% CPU.",
                            "suggested_correction": "Add a termination condition with break.",
                            "explanation": "Unbounded iteration prevents control flow from progressing."
                        })
                self.in_loop += 1
                self.generic_visit(node)
                self.in_loop -= 1

            def visit_Name(self, node):
                # Stage 2: Semantic - Undefined variable (NameError)
                if isinstance(node.ctx, ast.Load):
                    if node.id not in self.scope_stack[-1] and not node.id.startswith("_"):
                        ln = getattr(node, "lineno", 1)
                        col = getattr(node, "col_offset", 0) + 1
                        findings.append({
                            "title": f"Semantic Defect: Undefined Variable '{node.id}' (NameError)",
                            "stage": "Stage 2: Semantic checking",
                            "layer": "Semantic",
                            "severity": "CRITICAL",
                            "line": ln,
                            "column": col,
                            "problem": f"Variable or identifier '{node.id}' is used before being defined or imported.",
                            "location": f"Line {ln}, Column {col}",
                            "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                            "reason": f"Python looked for '{node.id}' in local and global namespaces, but found no matching definition.",
                            "impact": f"Crashes the application immediately with 'NameError: name \\'{node.id}\\' is not defined'.",
                            "correction": f"Define or assign a value to '{node.id}' before this line, or verify spelling.",
                            "example": f"{node.id} = 0  # Initialize variable\n{lines[ln - 1].strip() if ln - 1 < len(lines) else ''}",
                            "teacher_explanation": f"Before you can use a variable name like '{node.id}', Python needs to know what it refers to. Always assign it a starting value first!",
                            "confirmed_error": True,
                            "why_it_is_a_problem": f"Identifier '{node.id}' is referenced before definition.",
                            "how_it_affects_execution": f"Crashes with NameError: name '{node.id}' is not defined.",
                            "suggested_correction": f"Define '{node.id}' before this line.",
                            "explanation": f"Symbol '{node.id}' is missing from local and global symbol tables."
                        })
                self.generic_visit(node)

            def visit_BinOp(self, node):
                # Stage 4: Runtime - Division by Zero
                if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
                    is_zero_const = isinstance(node.right, ast.Constant) and node.right.value == 0
                    is_zero_var = isinstance(node.right, ast.Name) and node.right.id in self.zero_vars
                    if is_zero_const or is_zero_var:
                        ln = getattr(node, "lineno", 1)
                        col = getattr(node, "col_offset", 0) + 1
                        findings.append({
                            "title": "Runtime Defect: Definite Division by Zero (ZeroDivisionError)",
                            "stage": "Stage 4: Runtime and reliability analysis",
                            "layer": "Runtime",
                            "severity": "CRITICAL",
                            "line": ln,
                            "column": col,
                            "problem": "Arithmetic expression divides or takes modulo with a denominator of zero.",
                            "location": f"Line {ln}, Column {col}",
                            "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                            "reason": "Division by zero is undefined in mathematics and disallowed by programming language runtimes.",
                            "impact": "Triggers ZeroDivisionError immediately, halting execution and aborting any remaining operations.",
                            "correction": "Check that the denominator is not zero before dividing, e.g., 'if divisor != 0:'.",
                            "example": "if denominator != 0:\n    result = numerator / denominator\nelse:\n    result = 0",
                            "teacher_explanation": "Just as dividing 10 apples among 0 people makes no mathematical sense, computers cannot divide by 0 and throw an error to protect against corrupted numbers.",
                            "confirmed_error": True,
                            "why_it_is_a_problem": "Division or modulo by zero is mathematically undefined.",
                            "how_it_affects_execution": "Raises ZeroDivisionError immediately.",
                            "suggested_correction": "Validate that denominator is non-zero before dividing.",
                            "explanation": "Attempted arithmetic division with zero denominator."
                        })

                # Stage 2: Semantic - Type mismatch concatenation (str + int)
                if isinstance(node.op, ast.Add):
                    is_str_l = isinstance(node.left, ast.Constant) and isinstance(node.left.value, str)
                    is_num_r = isinstance(node.right, ast.Constant) and isinstance(node.right.value, (int, float))
                    is_num_l = isinstance(node.left, ast.Constant) and isinstance(node.left.value, (int, float))
                    is_str_r = isinstance(node.right, ast.Constant) and isinstance(node.right.value, str)
                    if (is_str_l and is_num_r) or (is_num_l and is_str_r):
                        ln = getattr(node, "lineno", 1)
                        col = getattr(node, "col_offset", 0) + 1
                        findings.append({
                            "title": "Semantic Defect: Incompatible Type Concatenation (TypeError)",
                            "stage": "Stage 2: Semantic checking",
                            "layer": "Semantic",
                            "severity": "HIGH",
                            "line": ln,
                            "column": col,
                            "problem": "Attempted to add or concatenate a string with a numeric integer/float.",
                            "location": f"Line {ln}, Column {col}",
                            "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                            "reason": "Python does not automatically convert numbers to strings when using the '+' operator.",
                            "impact": "Crashes at runtime with 'TypeError: can only concatenate str (not \"int\") to str'.",
                            "correction": "Convert the number using str() or use f-string formatting f'{val}'.",
                            "example": "message = f'Value: {number}'  # or 'Value: ' + str(number)",
                            "teacher_explanation": "Python is strongly typed: it won't guess whether you want to do math (addition) or text joining (concatenation). Convert the number to text explicitly with str() or f-strings!",
                            "confirmed_error": True,
                            "why_it_is_a_problem": "Python does not permit implicit type coercion with '+'.",
                            "how_it_affects_execution": "Raises TypeError at runtime.",
                            "suggested_correction": "Use str(val) or f-string formatting.",
                            "explanation": "Binary '+' requires identical types or explicit casting."
                        })
                self.generic_visit(node)

            def visit_Compare(self, node):
                # Stage 3: Logical - 'is' used on literal constant
                for op, comp in zip(node.ops, node.comparators):
                    if isinstance(op, (ast.Is, ast.IsNot)):
                        bad_l = isinstance(node.left, ast.Constant) and node.left.value not in (None, True, False)
                        bad_r = isinstance(comp, ast.Constant) and comp.value not in (None, True, False)
                        if bad_l or bad_r:
                            ln = getattr(node, "lineno", 1)
                            col = getattr(node, "col_offset", 0) + 1
                            findings.append({
                                "title": "Logical Defect: Identity Comparison 'is' Used on Literal Value",
                                "stage": "Stage 3: Logical error detection",
                                "layer": "Logical",
                                "severity": "MEDIUM",
                                "line": ln,
                                "column": col,
                                "problem": "Using 'is' to compare literal numbers or strings instead of equality '=='.",
                                "location": f"Line {ln}, Column {col}",
                                "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                                "reason": "'is' tests object identity (memory address in RAM), while '==' checks whether values are equal.",
                                "impact": "Can evaluate to False unexpectedly for numbers or strings allocated in different memory slots.",
                                "correction": "Replace 'is' with '==' (or 'is not' with '!=').",
                                "example": "if score == 100:  # Use == for values, 'is' only for None",
                                "teacher_explanation": "Think of '==' as asking 'Are these two books identical in content?' and 'is' as asking 'Is this the exact same physical copy of the book?' Always use '==' for numbers and text!",
                                "confirmed_error": True,
                                "why_it_is_a_problem": "'is' checks memory identity; '==' checks value equality.",
                                "how_it_affects_execution": "Produces unpredictable False results on values outside small integer cache.",
                                "suggested_correction": "Replace 'is' with '=='.",
                                "explanation": "'is' is reserved for identity checks with singletons like None."
                            })
                self.generic_visit(node)

            def visit_Call(self, node):
                # Stage 3: Logical - Off-by-one in range(len(...) + 1)
                if isinstance(node.func, ast.Name) and node.func.id == "range":
                    for arg in node.args:
                        if isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Add):
                            has_len = (isinstance(arg.left, ast.Call) and getattr(arg.left.func, "id", "") == "len") or \
                                      (isinstance(arg.right, ast.Call) and getattr(arg.right.func, "id", "") == "len")
                            has_one = (isinstance(arg.left, ast.Constant) and arg.left.value == 1) or \
                                      (isinstance(arg.right, ast.Constant) and arg.right.value == 1)
                            if has_len and has_one:
                                ln = getattr(node, "lineno", 1)
                                col = getattr(node, "col_offset", 0) + 1
                                findings.append({
                                    "title": "Logical Defect: Off-By-One Indexing in range(len(...) + 1)",
                                    "stage": "Stage 3: Logical error detection",
                                    "layer": "Logical",
                                    "severity": "HIGH",
                                    "line": ln,
                                    "column": col,
                                    "problem": "Loop range generates an index equal to len(sequence), exceeding array boundaries.",
                                    "location": f"Line {ln}, Column {col}",
                                    "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                                    "reason": "Sequences are 0-indexed, so the highest valid index is len - 1. Adding 1 generates an invalid index.",
                                    "impact": "Crashes on the final iteration with 'IndexError: list index out of range'.",
                                    "correction": "Use range(len(sequence)) or iterate directly: 'for item in sequence:'.",
                                    "example": "for i in range(len(items)):\n    print(items[i])",
                                    "teacher_explanation": "If a list has 5 items, their indices are 0, 1, 2, 3, 4. There is no index 5! So range(len + 1) asks for an item that doesn't exist.",
                                    "confirmed_error": True,
                                    "why_it_is_a_problem": "Sequences in Python are 0-indexed with upper bound len-1.",
                                    "how_it_affects_execution": "Raises IndexError on final iteration.",
                                    "suggested_correction": "Use range(len(sequence)).",
                                    "explanation": "Off-by-one bounds exceed the allocated array length."
                                })

                # Stage 5: Security - eval() / exec()
                if isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
                    ln = getattr(node, "lineno", 1)
                    col = getattr(node, "col_offset", 0) + 1
                    findings.append({
                        "title": f"Security Defect: Dangerous Dynamic Execution '{node.func.id}()' (CWE-95)",
                        "stage": "Stage 5: Security analysis",
                        "layer": "Security",
                        "severity": "CRITICAL",
                        "line": ln,
                        "column": col,
                        "problem": f"Built-in function '{node.func.id}()' executes arbitrary text as Python bytecode.",
                        "location": f"Line {ln}, Column {col}",
                        "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                        "reason": f"'{node.func.id}()' compiles and evaluates string input directly in the running process.",
                        "impact": "Allows attackers to execute arbitrary system commands, delete files, or steal credentials (RCE).",
                        "correction": "Use ast.literal_eval() for safe data structures or write an explicit parser.",
                        "example": "import ast\nsafe_data = ast.literal_eval(user_input)",
                        "teacher_explanation": "Using eval() is like leaving the front door of your house wide open with a sign saying 'Anyone can enter and do whatever they want'. Always use safe parsing methods instead!",
                        "confirmed_error": True,
                        "why_it_is_a_problem": f"'{node.func.id}()' evaluates arbitrary string input without validation.",
                        "how_it_affects_execution": "Enables Remote Arbitrary Code Execution (RCE).",
                        "suggested_correction": "Use ast.literal_eval() for safe data deserialization.",
                        "explanation": "Dynamic execution bypasses application boundaries."
                    })

                # Stage 5: Security - subprocess shell=True or os.system
                is_os_sys = isinstance(node.func, ast.Attribute) and getattr(node.func.value, "id", "") == "os" and node.func.attr == "system"
                is_sub_shell = False
                if isinstance(node.func, ast.Attribute) and getattr(node.func.value, "id", "") == "subprocess":
                    for kw in node.keywords:
                        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            is_sub_shell = True

                if is_os_sys or is_sub_shell:
                    ln = getattr(node, "lineno", 1)
                    col = getattr(node, "col_offset", 0) + 1
                    findings.append({
                        "title": "Security Defect: Command Injection Risk (CWE-78)",
                        "stage": "Stage 5: Security analysis",
                        "layer": "Security",
                        "severity": "CRITICAL",
                        "line": ln,
                        "column": col,
                        "problem": "Executing shell commands directly with os.system or shell=True.",
                        "location": f"Line {ln}, Column {col}",
                        "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                        "reason": "Passing unsanitized strings to the OS shell allows command chaining using ';', '&', or '|'.",
                        "impact": "Enables Command Injection: an attacker can append destructive commands like 'rm -rf' or 'format c:'.",
                        "correction": "Use subprocess.run(['command', 'arg1', 'arg2'], shell=False) with an argument list.",
                        "example": "subprocess.run(['ping', '-c', '1', host], check=True)",
                        "teacher_explanation": "When you pass a raw string to the shell, special characters like semicolon ';' tell the shell 'Run this first command, and then immediately run whatever comes next'. Using a list of arguments prevents this attack entirely.",
                        "confirmed_error": True,
                        "why_it_is_a_problem": "Raw shell execution allows command injection via shell metacharacters.",
                        "how_it_affects_execution": "Direct vector for hostile system commands.",
                        "suggested_correction": "Use subprocess.run with argument list and shell=False.",
                        "explanation": "Argument lists bypass the system shell interpreter."
                    })

                # Stage 4: Reliability - open() without with
                if isinstance(node.func, ast.Name) and node.func.id == "open":
                    ln = getattr(node, "lineno", 1)
                    line_str = lines[ln - 1] if ln - 1 < len(lines) else ""
                    if "with " not in line_str:
                        col = getattr(node, "col_offset", 0) + 1
                        findings.append({
                            "title": "Reliability Defect: Unclosed File Resource (open without 'with')",
                            "stage": "Stage 4: Runtime and reliability analysis",
                            "layer": "Runtime",
                            "severity": "MEDIUM",
                            "line": ln,
                            "column": col,
                            "problem": "File opened with open() without using a 'with' context manager.",
                            "location": f"Line {ln}, Column {col}",
                            "problematic_code": line_str.strip(),
                            "reason": "If an error occurs while reading or writing, the file handle remains locked in memory.",
                            "impact": "Causes file descriptor leaks, Windows file locking issues, and unwritten buffered data.",
                            "correction": "Refactor to use a context manager: 'with open(...) as f:'.",
                            "example": "with open('data.txt', 'r') as f:\n    content = f.read()",
                            "teacher_explanation": "A context manager 'with open(...)' is like a door that automatically shuts behind you when you leave the room, even if you trip and fall!",
                            "confirmed_error": True,
                            "why_it_is_a_problem": "Leaves file handles open indefinitely if an exception occurs.",
                            "how_it_affects_execution": "Causes descriptor exhaustion and Windows file locks.",
                            "suggested_correction": "Use 'with open(...) as f:'.",
                            "explanation": "Context managers guarantee deterministic file closing."
                        })

                # Stage 4: Reliability - int(input()) without error handling
                if isinstance(node.func, ast.Name) and node.func.id == "int":
                    has_input = any(
                        isinstance(arg, ast.Call) and getattr(arg.func, "id", "") == "input"
                        for arg in node.args
                    )
                    if has_input:
                        ln = getattr(node, "lineno", 1)
                        findings.append({
                            "title": "Reliability Defect: Unvalidated User Input Conversion (ValueError)",
                            "stage": "Stage 4: Runtime and reliability analysis",
                            "layer": "Runtime",
                            "severity": "MEDIUM",
                            "line": ln,
                            "column": 1,
                            "problem": "Converting input() directly to int() without exception handling.",
                            "location": f"Line {ln}",
                            "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                            "reason": "If the user enters letters or symbols (e.g. 'abc'), int() cannot parse it.",
                            "impact": "Immediately crashes the program with ValueError: invalid literal for int().",
                            "correction": "Wrap the conversion in a try-except ValueError block with a retry prompt.",
                            "example": "try:\n    age = int(input('Enter age: '))\nexcept ValueError:\n    print('Please enter a valid integer')",
                            "teacher_explanation": "Users don't always type what you expect! Always protect conversions with try/except so your program politely asks again instead of crashing.",
                            "confirmed_error": False,
                            "why_it_is_a_problem": "Non-numeric input triggers unhandled ValueError.",
                            "how_it_affects_execution": "Terminates program on invalid user input.",
                            "suggested_correction": "Wrap with try-except ValueError.",
                            "explanation": "Defensive programming requires input validation."
                        })

                self.generic_visit(node)

            def visit_ExceptHandler(self, node):
                # Stage 4: Reliability - Bare except:
                if node.type is None:
                    ln = getattr(node, "lineno", 1)
                    col = getattr(node, "col_offset", 0) + 1
                    findings.append({
                        "title": "Reliability Defect: Bare 'except:' Clause Masks System Interrupts",
                        "stage": "Stage 4: Runtime and reliability analysis",
                        "layer": "Runtime",
                        "severity": "MEDIUM",
                        "line": ln,
                        "column": col,
                        "problem": "Catching all exceptions with a bare 'except:' clause.",
                        "location": f"Line {ln}, Column {col}",
                        "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "except:",
                        "reason": "A bare 'except:' catches BaseException, which includes SystemExit and KeyboardInterrupt (Ctrl+C).",
                        "impact": "Masks critical bugs and prevents users from stopping runaway scripts with Ctrl+C.",
                        "correction": "Catch specific exceptions like 'except Exception as e:' or 'except ValueError:'.",
                        "example": "try:\n    # ... work ...\nexcept Exception as e:\n    print(f'Error occurred: {e}')",
                        "teacher_explanation": "A bare 'except:' is like an umbrella that catches everything—including the fire alarm! Catch specific exceptions so real system signals can still get through.",
                        "confirmed_error": True,
                        "why_it_is_a_problem": "Catches BaseException indiscriminately, intercepting SystemExit and KeyboardInterrupt.",
                        "how_it_affects_execution": "Masks critical runtime failures and blocks clean process shutdown.",
                        "suggested_correction": "Catch specific exceptions: 'except Exception as e:'.",
                        "explanation": "Exception handling should be targeted to anticipated failure modes."
                    })
                self.generic_visit(node)

        visitor = PythonDeepVisitor()
        visitor.visit(tree)

        return findings

    @classmethod
    def _check_unreachable_python_code(cls, tree: ast.AST, lines: List[str], findings: List[Dict[str, Any]]):
        """Identifies dead code following terminal statements."""
        def check_body(body: List[ast.stmt]):
            terminal_hit = False
            for stmt in body:
                if terminal_hit:
                    ln = getattr(stmt, "lineno", 1)
                    col = getattr(stmt, "col_offset", 0) + 1
                    findings.append({
                        "title": "Logical Defect: Unreachable Dead Code",
                        "stage": "Stage 3: Logical error detection",
                        "layer": "Logical",
                        "severity": "MEDIUM",
                        "line": ln,
                        "column": col,
                        "problem": "Statement immediately follows a terminal return, raise, break, or continue in the same block.",
                        "location": f"Line {ln}, Column {col}",
                        "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                        "reason": "Control flow exits the block before this instruction can ever be reached.",
                        "impact": "Dead code confuses developers, wastes bytes, and indicates a logical misunderstanding.",
                        "correction": "Remove the unreachable statement or move it before the return/break.",
                        "example": "# Move logic before the return statement:\ncompute_metric()\nreturn result",
                        "teacher_explanation": "Once a function executes 'return', it immediately leaves the room and goes home! Anything written after that line will never be seen or executed.",
                        "confirmed_error": True,
                        "why_it_is_a_problem": "Statement immediately follows a terminal return or break.",
                        "how_it_affects_execution": "This instruction will never be reached during execution.",
                        "suggested_correction": "Relocate prior to terminal statement or delete dead code.",
                        "explanation": "Control flow leaves the block prior to reaching this statement."
                    })
                if isinstance(stmt, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                    terminal_hit = True

        for node in ast.walk(tree):
            if hasattr(node, "body") and isinstance(node.body, list):
                check_body(node.body)
            if hasattr(node, "orelse") and isinstance(node.orelse, list):
                check_body(node.orelse)

    @classmethod
    def _scan_python_regex_fallback(cls, lines: List[str], findings: List[Dict[str, Any]]):
        """Fallback pattern matching when AST compilation fails."""
        for idx, line in enumerate(lines, 1):
            clean = line.strip()
            if re.search(r"\b(?:eval|exec)\s*\(", clean):
                findings.append({
                    "title": "Security Defect: Dangerous Dynamic Execution eval/exec (CWE-95)",
                    "stage": "Stage 5: Security analysis",
                    "layer": "Security",
                    "severity": "CRITICAL",
                    "line": idx,
                    "column": clean.find("eval") + 1 if "eval" in clean else clean.find("exec") + 1,
                    "problem": "Dynamic execution executes unvalidated arbitrary code.",
                    "location": f"Line {idx}",
                    "problematic_code": clean,
                    "reason": "eval/exec executes arbitrary text.",
                    "impact": "Remote code execution.",
                    "correction": "Use ast.literal_eval().",
                    "example": "import ast\nast.literal_eval(data)",
                    "teacher_explanation": "Never use eval with untrusted input.",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "Dynamic execution executes unvalidated arbitrary code.",
                    "how_it_affects_execution": "Direct vector for remote code execution.",
                    "suggested_correction": "Use ast.literal_eval().",
                    "explanation": "Dynamic execution violates security boundaries."
                })

    # =========================================================================
    # STAGE 1-5: C & C++ ANALYZER
    # =========================================================================
    @classmethod
    def _analyze_c_cpp(cls, code: str, is_cpp: bool = False) -> List[Dict[str, Any]]:
        findings = []
        lines = code.split("\n")
        lang_label = "C++" if is_cpp else "C"

        has_malloc = False
        has_free = bool(re.search(r"\b(?:free|delete|delete\[\])\b", code))
        brace_depth = 0
        has_main = False
        main_has_return = False

        for idx, line in enumerate(lines, 1):
            clean = line.strip()
            if not clean or clean.startswith("//") or clean.startswith("/*"):
                continue

            if "int main" in clean or "void main" in clean:
                has_main = True
                if "void main" in clean:
                    findings.append({
                        "title": "Semantic Defect: Non-Standard 'void main()' Signature",
                        "stage": "Stage 2: Semantic checking",
                        "layer": "Semantic",
                        "severity": "HIGH",
                        "line": idx,
                        "column": clean.find("void") + 1,
                        "problem": "'void main()' violates ISO C and C++ standards.",
                        "location": f"Line {idx}",
                        "problematic_code": clean,
                        "reason": "The C/C++ runtime expects main to return an integer exit status to the operating system.",
                        "impact": "May fail compilation or produce undefined exit codes in strict environments.",
                        "correction": "Change return type to 'int main()' and return 0 at the end.",
                        "example": "int main(int argc, char *argv[]) {\n    // ...\n    return 0;\n}",
                        "teacher_explanation": "In C and C++, the operating system needs an integer return code (0 for success, non-zero for error) to know whether your program ran successfully.",
                        "confirmed_error": True,
                        "why_it_is_a_problem": "ISO standards mandate int return type for main.",
                        "how_it_affects_execution": "Can cause undefined exit codes.",
                        "suggested_correction": "Use 'int main()' and 'return 0;'.",
                        "explanation": "Standard main signature is int main()."
                    })

            if "return " in clean and has_main:
                main_has_return = True

            # Stage 1: Syntax - Brace matching
            for char in clean:
                if char == "{":
                    brace_depth += 1
                elif char == "}":
                    brace_depth -= 1
                    if brace_depth < 0:
                        findings.append({
                            "title": "Syntax Defect: Unmatched Closing Brace '}'",
                            "stage": "Stage 1: Syntax checking",
                            "layer": "Syntax",
                            "severity": "CRITICAL",
                            "line": idx,
                            "column": clean.find("}") + 1,
                            "problem": "Encountered closing brace '}' without a matching opening brace '{'.",
                            "location": f"Line {idx}",
                            "problematic_code": clean,
                            "reason": "Braces must strictly match in pairs to define code blocks.",
                            "impact": f"GCC/G++ compiler will abort with 'error: extraneous closing brace'.",
                            "correction": "Remove the extra '}' or ensure all opening braces are paired.",
                            "example": "int main() {\n    return 0;\n} // Ensure matching braces",
                            "teacher_explanation": "Think of curly braces like open and closed quotation marks: you can never close a quote you never opened!",
                            "confirmed_error": True,
                            "why_it_is_a_problem": "Extraneous closing brace violates block structure.",
                            "how_it_affects_execution": "Compilation aborts with syntax error.",
                            "suggested_correction": "Remove extraneous brace.",
                            "explanation": "Braces must be balanced."
                        })
                        brace_depth = 0

            # Stage 1: Syntax - Missing terminating semicolon
            if re.search(r"^\s*(?:int|float|double|char|long|return|printf|cout|scanf|cin)\b[^;{}()]+$", clean) and not clean.endswith((",", ";", "{", "}", "\\")):
                if not re.search(r"\b(?:main|if|else|for|while|switch|struct|class)\b", clean):
                    findings.append({
                        "title": "Syntax Defect: Missing Terminating Semicolon ';'",
                        "stage": "Stage 1: Syntax checking",
                        "layer": "Syntax",
                        "severity": "CRITICAL",
                        "line": idx,
                        "column": len(clean) + 1,
                        "problem": "Statement is missing a terminating semicolon ';'.",
                        "location": f"Line {idx}",
                        "problematic_code": clean,
                        "reason": f"{lang_label} requires every expression statement to end with a semicolon.",
                        "impact": f"Compilation fails with 'error: expected ';' before ...'.",
                        "correction": f"Add ';' to the end: '{clean};'",
                        "example": f"{clean};",
                        "teacher_explanation": "In C and C++, semicolons act like periods at the end of sentences. Without the semicolon, the compiler thinks the next line is part of this one!",
                        "confirmed_error": True,
                        "why_it_is_a_problem": "Statement grammar mandates statement termination with semicolon ';'.",
                        "how_it_affects_execution": "Compiler fails with expected semicolon error.",
                        "suggested_correction": f"Append ';' at the end: '{clean};'",
                        "explanation": f"{lang_label} is a semicolon-terminated language."
                    })

            # Stage 3: Logical - Assignment in conditional if (x = 5)
            if re.search(r"\bif\s*\(\s*[a-zA-Z_]\w*\s*=\s*[^=]", clean):
                col = clean.find("=") + 1
                findings.append({
                    "title": "Logical Defect: Accidental Assignment '=' in Conditional Expression",
                    "stage": "Stage 3: Logical error detection",
                    "layer": "Logical",
                    "severity": "HIGH",
                    "line": idx,
                    "column": col,
                    "problem": "Single '=' used inside an if condition assigns a value rather than checking equality.",
                    "location": f"Line {idx}, Column {col}",
                    "problematic_code": clean,
                    "reason": "Single '=' is the assignment operator; comparison requires '=='.",
                    "impact": "Overwrites the variable and evaluates to truthiness of the assigned value, causing logic bugs.",
                    "correction": "Replace '=' with '==' to test for equality.",
                    "example": "if (x == 5) { // Compare with ==",
                    "teacher_explanation": "Single '=' means 'put this value into the variable'. Double '==' means 'are these two things equal?' Inside an if statement, you almost always want double '=='!",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "Single '=' assigns a value instead of testing equality.",
                    "how_it_affects_execution": "Overwrites variable and causes logic inversion.",
                    "suggested_correction": "Use comparison operator '==' instead of assignment '='.",
                    "explanation": "Assignment inside if conditions is almost always an accidental bug."
                })

            # Stage 4: Runtime - Division by Zero
            if re.search(r"/\s*0(?![0-9])|%\s*0(?![0-9])", clean):
                col = clean.find("/") + 1
                findings.append({
                    "title": "Runtime Defect: Division by Zero",
                    "stage": "Stage 4: Runtime and reliability analysis",
                    "layer": "Runtime",
                    "severity": "CRITICAL",
                    "line": idx,
                    "column": col,
                    "problem": "Division or modulo by literal zero.",
                    "location": f"Line {idx}, Column {col}",
                    "problematic_code": clean,
                    "reason": "Hardware arithmetic unit cannot divide by zero.",
                    "impact": "Triggers SIGFPE (Floating Point Exception) and crashes the application with a core dump.",
                    "correction": "Validate that the divisor is non-zero before dividing.",
                    "example": "if (divisor != 0) {\n    result = numerator / divisor;\n}",
                    "teacher_explanation": "Dividing by zero causes a CPU hardware fault. Always guard division with an if statement!",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "Division by zero is undefined.",
                    "how_it_affects_execution": "Triggers SIGFPE and terminates process.",
                    "suggested_correction": "Validate divisor is non-zero.",
                    "explanation": "Hardware fault terminates user space process."
                })

            # Stage 5: Security - gets()
            if re.search(r"\bgets\s*\(", clean):
                col = clean.find("gets") + 1
                findings.append({
                    "title": "Security Defect: Critical Buffer Overflow Vulnerability gets() (CWE-120 / CWE-242)",
                    "stage": "Stage 5: Security analysis",
                    "layer": "Security",
                    "severity": "CRITICAL",
                    "line": idx,
                    "column": col,
                    "problem": "Use of inherently dangerous 'gets()' function.",
                    "location": f"Line {idx}, Column {col}",
                    "problematic_code": clean,
                    "reason": "'gets()' performs no bounds checking on the destination buffer.",
                    "impact": "Any input longer than the buffer smashes the stack and allows remote code execution (CWE-120).",
                    "correction": "Replace with safe 'fgets(buffer, sizeof(buffer), stdin)'.",
                    "example": "fgets(buffer, sizeof(buffer), stdin);",
                    "teacher_explanation": "gets() was completely removed from the C standard because it is impossible to use safely. If a user enters 100 characters into a 10-byte buffer, it overwrites computer memory. Always use fgets()!",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "'gets()' performs no destination buffer bounds checking.",
                    "how_it_affects_execution": "Corrupts call stack enabling arbitrary code execution.",
                    "suggested_correction": "Replace with bounds-checked 'fgets(buffer, sizeof(buffer), stdin)'.",
                    "explanation": "gets() was removed from C11 due to inherent exploitability."
                })

            # Stage 5: Security - strcpy / sprintf
            if re.search(r"\b(?:strcpy|sprintf)\s*\(", clean) and not is_cpp:
                fn_name = "strcpy" if "strcpy" in clean else "sprintf"
                findings.append({
                    "title": f"Security Defect: Unbounded Memory Write {fn_name}() (CWE-120)",
                    "stage": "Stage 5: Security analysis",
                    "layer": "Security",
                    "severity": "HIGH",
                    "line": idx,
                    "column": clean.find(fn_name) + 1,
                    "problem": f"'{fn_name}()' writes into destination buffers without checking maximum capacity.",
                    "location": f"Line {idx}",
                    "problematic_code": clean,
                    "reason": "String functions without bounds checks write beyond the buffer boundary.",
                    "impact": "Buffer overflow, memory corruption, and security compromise.",
                    "correction": f"Replace with safe 'strncpy(dest, src, sizeof(dest)-1)' or 'snprintf(...)'.",
                    "example": "strncpy(dest, src, sizeof(dest) - 1);\ndest[sizeof(dest) - 1] = '\\0';",
                    "teacher_explanation": "Unbounded string copying is like pouring a gallon of water into a coffee cup: it spills everywhere! Always specify the exact size of the container.",
                    "confirmed_error": True,
                    "why_it_is_a_problem": f"'{fn_name}()' writes without enforcing destination capacity.",
                    "how_it_affects_execution": "Triggers buffer overflow and stack smashing.",
                    "suggested_correction": f"Replace with strncpy or snprintf.",
                    "explanation": "Unbounded string operations are primary vectors for binary exploitation."
                })

            if re.search(r"\b(?:malloc|calloc)\s*\(", clean):
                has_malloc = True

        # Unclosed braces at EOF
        if brace_depth > 0:
            findings.append({
                "title": f"Syntax Defect: Unclosed Block ({brace_depth} Missing '}}' Braces)",
                "stage": "Stage 1: Syntax checking",
                "layer": "Syntax",
                "severity": "CRITICAL",
                "line": len(lines),
                "column": 1,
                "problem": f"Reached end of file with {brace_depth} unclosed block(s).",
                "location": f"Line {len(lines)}",
                "problematic_code": "End of file",
                "reason": "Opening curly braces '{' were not closed before the end of the file.",
                "impact": "Compilation fails with 'error: expected '}' at end of input'.",
                "correction": "Add matching closing braces '}' to close all opened functions or blocks.",
                "example": "}\n",
                "teacher_explanation": "Every block opened with '{' must be closed with '}' before the end of your program.",
                "confirmed_error": True,
                "why_it_is_a_problem": "Scope blocks remain open at end of compilation unit.",
                "how_it_affects_execution": "Compilation fails with expected '}' at end of input.",
                "suggested_correction": "Add matching closing braces '}'.",
                "explanation": "All curly braces must be balanced."
            })

        # Memory leak check
        if has_malloc and not has_free:
            findings.append({
                "title": "Performance / Reliability Defect: Potential Memory Leak (malloc without free) (CWE-401)",
                "stage": "Stage 4: Runtime and reliability analysis",
                "layer": "Performance",
                "severity": "HIGH",
                "line": 1,
                "column": 1,
                "problem": "Heap memory allocated via malloc/calloc is never released with free().",
                "location": "Line 1",
                "problematic_code": "malloc() allocation without free()",
                "reason": "C does not have garbage collection: heap memory must be freed manually.",
                "impact": "Long-running programs gradually consume all system RAM, causing Out-Of-Memory crashes.",
                "correction": "Ensure every malloc() is paired with a corresponding 'free(ptr);' call.",
                "example": "int *ptr = malloc(sizeof(int) * 10);\n// ... use ptr ...\nfree(ptr);",
                "teacher_explanation": "In C, asking for heap memory with malloc is like borrowing a library book. If you never return it with free(), the library runs out of books!",
                "confirmed_error": True,
                "why_it_is_a_problem": "Dynamically allocated heap memory is never deallocated.",
                "how_it_affects_execution": "Exhausts system virtual memory, triggering OS OOM killer.",
                "suggested_correction": "Ensure every allocation is paired with free(ptr).",
                "explanation": "Manual memory management in C requires explicit deallocation."
            })

        return findings

    # =========================================================================
    # STAGE 1-5: JAVA ANALYZER
    # =========================================================================
    @classmethod
    def _analyze_java(cls, code: str) -> List[Dict[str, Any]]:
        findings = []
        lines = code.split("\n")
        brace_depth = 0

        for idx, line in enumerate(lines, 1):
            clean = line.strip()
            if not clean or clean.startswith("//") or clean.startswith("/*"):
                continue

            for char in clean:
                if char == "{":
                    brace_depth += 1
                elif char == "}":
                    brace_depth -= 1

            # Stage 1: Syntax - Missing semicolon
            if re.search(r"^\s*(?:int|double|float|String|boolean|return)\s+[^;{}()]+$", clean) and not clean.endswith((",", ";", "{", "}", "\\")):
                if not re.search(r"\b(?:class|public|private|protected|if|else|for|while)\b", clean):
                    findings.append({
                        "title": "Syntax Defect: Missing Terminating Semicolon ';'",
                        "stage": "Stage 1: Syntax checking",
                        "layer": "Syntax",
                        "severity": "CRITICAL",
                        "line": idx,
                        "column": len(clean) + 1,
                        "problem": "Java statement is missing a terminating semicolon ';'.",
                        "location": f"Line {idx}",
                        "problematic_code": clean,
                        "reason": "Java grammar mandates semicolons at the end of statement declarations.",
                        "impact": "javac compiler aborts with 'error: ';' expected'.",
                        "correction": f"Add ';' to the end of the line: '{clean};'",
                        "example": f"{clean};",
                        "teacher_explanation": "Statements in Java must always end with a semicolon. The compiler uses it to know where one command ends and the next begins.",
                        "confirmed_error": True,
                        "why_it_is_a_problem": "Java statements must terminate with a semicolon ';'.",
                        "how_it_affects_execution": "javac compiler aborts with expected semicolon.",
                        "suggested_correction": f"Add ';' to the end: '{clean};'",
                        "explanation": "Standard Java statement grammar requires terminating semicolons."
                    })

            # Stage 3: Logical - String comparison with ==
            if re.search(r"""(?:["'].*["']|\bString\b|\b[a-zA-Z_]\w*)\s*==\s*(?:["'].*["']|[a-zA-Z_]\w*)""", clean) and "null" not in clean:
                if '"' in clean or "'" in clean:
                    col = clean.find("==") + 1
                    findings.append({
                        "title": "Logical Defect: String Comparison Using '==' Instead of .equals()",
                        "stage": "Stage 3: Logical error detection",
                        "layer": "Logical",
                        "severity": "HIGH",
                        "line": idx,
                        "column": col,
                        "problem": "Comparing String objects using '==' operator instead of .equals().",
                        "location": f"Line {idx}, Column {col}",
                        "problematic_code": clean,
                        "reason": "'==' in Java checks reference identity (memory address in RAM), not string characters.",
                        "impact": "Evaluates to False even when both strings have identical characters, causing subtle logic bugs.",
                        "correction": "Use str1.equals(str2) or Objects.equals(str1, str2).",
                        "example": "if (str1.equals(str2)) { // Compare string contents",
                        "teacher_explanation": "In Java, '==' asks 'Are these pointing to the exact same object in memory?' To compare the actual words/text inside strings, always use .equals()!",
                        "confirmed_error": True,
                        "why_it_is_a_problem": "'==' tests memory address reference, not string content.",
                        "how_it_affects_execution": "Evaluates to false unexpectedly for dynamically allocated strings.",
                        "suggested_correction": "Use str1.equals(str2).",
                        "explanation": "Strings in Java are reference objects; equality requires .equals()."
                    })

            # Stage 4: Runtime - Division by Zero
            if re.search(r"/\s*0(?![0-9])|%\s*0(?![0-9])", clean):
                col = clean.find("/") + 1
                findings.append({
                    "title": "Runtime Defect: Division by Zero (ArithmeticException)",
                    "stage": "Stage 4: Runtime and reliability analysis",
                    "layer": "Runtime",
                    "severity": "CRITICAL",
                    "line": idx,
                    "column": col,
                    "problem": "Integer division or modulo by literal zero.",
                    "location": f"Line {idx}, Column {col}",
                    "problematic_code": clean,
                    "reason": "Arithmetic division by zero is undefined in Java JVM specification.",
                    "impact": "Throws java.lang.ArithmeticException: / by zero, terminating the thread.",
                    "correction": "Validate that the denominator is not zero before dividing.",
                    "example": "if (denominator != 0) {\n    int result = numerator / denominator;\n}",
                    "teacher_explanation": "Integer division by zero causes the JVM to throw an ArithmeticException. Always verify the divisor is non-zero first!",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "Integer division by 0 is undefined in JVM specification.",
                    "how_it_affects_execution": "Throws ArithmeticException at runtime.",
                    "suggested_correction": "Verify denominator is non-zero before division.",
                    "explanation": "Integer division by zero causes thread termination."
                })

            # Stage 5: Security - SQL Injection string concatenation
            if re.search(r"(?:SELECT|INSERT|UPDATE|DELETE).*\+.*(?:request|param|user|input|id)", clean, re.IGNORECASE):
                col = clean.find("+") + 1
                findings.append({
                    "title": "Security Defect: SQL Injection Risk via String Concatenation (CWE-89)",
                    "stage": "Stage 5: Security analysis",
                    "layer": "Security",
                    "severity": "CRITICAL",
                    "line": idx,
                    "column": col,
                    "problem": "Building dynamic SQL queries via string concatenation with '+' operator.",
                    "location": f"Line {idx}, Column {col}",
                    "problematic_code": clean,
                    "reason": "Unsanitized input concatenated into SQL statements allows attackers to alter query logic.",
                    "impact": "Allows attackers to bypass authentication, dump database tables, or destroy data.",
                    "correction": "Use PreparedStatement with parameterized '?' placeholders.",
                    "example": "PreparedStatement ps = conn.prepareStatement(\"SELECT * FROM users WHERE id = ?\");\nps.setString(1, userId);",
                    "teacher_explanation": "Never glue user input directly into SQL commands with '+'. Always use prepared statements with '?' placeholders so the database knows input is just data, not executable code!",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "Dynamic SQL queries via string concatenation allow parameter breakout.",
                    "how_it_affects_execution": "Enables SQL injection to dump or drop tables.",
                    "suggested_correction": "Use PreparedStatement with parameterized '?' placeholders.",
                    "explanation": "Parameterized queries decouple query logic from data."
                })

        return findings

    # =========================================================================
    # STAGE 1-5: JAVASCRIPT & TYPESCRIPT ANALYZER
    # =========================================================================
    @classmethod
    def _analyze_javascript(cls, code: str) -> List[Dict[str, Any]]:
        findings = []
        lines = code.split("\n")

        for idx, line in enumerate(lines, 1):
            clean = line.strip()
            if not clean or clean.startswith("//") or clean.startswith("/*"):
                continue

            # Stage 3: Logical - Loose equality == or !=
            if re.search(r"[^=!><]==[^=]", clean) or re.search(r"[^=!><]!=[^=]", clean):
                col = clean.find("==") + 1 if "==" in clean else clean.find("!=") + 1
                findings.append({
                    "title": "Logical Defect: Loose Equality Operator (== or !=) Causes Implicit Coercion",
                    "stage": "Stage 3: Logical error detection",
                    "layer": "Logical",
                    "severity": "LOW",
                    "line": idx,
                    "column": col,
                    "problem": "Using loose equality '==' or '!=' triggers automatic JavaScript type coercion.",
                    "location": f"Line {idx}, Column {col}",
                    "problematic_code": clean,
                    "reason": "JavaScript converts operands behind the scenes, creating surprising truths (e.g., '' == 0 is true, false == '0' is true).",
                    "impact": "Causes subtle logical edge-case bugs and unexpected branch execution.",
                    "correction": "Replace with strict equality '===' or strict inequality '!=='.",
                    "example": "if (status === 'active') { // Use === for strict comparison",
                    "teacher_explanation": "JavaScript has two equality operators: '==' (which tries to convert types magically) and '===' (which checks both value and type strictly). Always use '===' to avoid unexpected surprises!",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "Loose equality triggers type coercion before comparison.",
                    "how_it_affects_execution": "Causes unexpected truthy/falsy behavior on edge-cases.",
                    "suggested_correction": "Replace with strict equality '==='.",
                    "explanation": "Strict equality verifies value and type without coercion."
                })

            # Stage 3: Logical - Direct comparison with NaN
            if re.search(r"[=!]==?\s*NaN\b|\bNaN\s*[=!]==", clean):
                findings.append({
                    "title": "Logical Defect: Direct Comparison with NaN Always Evaluates to False",
                    "stage": "Stage 3: Logical error detection",
                    "layer": "Logical",
                    "severity": "HIGH",
                    "line": idx,
                    "column": clean.find("NaN") + 1,
                    "problem": "Comparing a variable directly to NaN with == or ===.",
                    "location": f"Line {idx}",
                    "problematic_code": clean,
                    "reason": "According to IEEE-754 floating-point standards, NaN is never equal to anything—not even NaN itself (NaN === NaN is false).",
                    "impact": "Condition will never evaluate to true, causing dead code or missed error handling.",
                    "correction": "Use Number.isNaN(val) or isNaN(val) to check for NaN.",
                    "example": "if (Number.isNaN(value)) { // Correct way to check for NaN",
                    "teacher_explanation": "In JavaScript, NaN means 'Not a Number'. Curiously, NaN is not equal to anything, including another NaN! Always use Number.isNaN(x) instead of x === NaN.",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "According to IEEE-754, NaN === NaN is false.",
                    "how_it_affects_execution": "Condition will never evaluate to true.",
                    "suggested_correction": "Use Number.isNaN(val).",
                    "explanation": "NaN checks require standard library functions."
                })

            # Stage 5: Security - eval() or Function()
            if re.search(r"\b(?:eval|Function)\s*\(", clean):
                col = clean.find("eval") + 1 if "eval" in clean else clean.find("Function") + 1
                findings.append({
                    "title": "Security Defect: Unsafe Dynamic Code Execution eval() (CWE-95)",
                    "stage": "Stage 5: Security analysis",
                    "layer": "Security",
                    "severity": "CRITICAL",
                    "line": idx,
                    "column": col,
                    "problem": "Executing dynamic code via eval() or Function() constructor.",
                    "location": f"Line {idx}, Column {col}",
                    "problematic_code": clean,
                    "reason": "eval() interprets strings directly as executable JavaScript code in the browser.",
                    "impact": "Opens direct Cross-Site Scripting (XSS) and code injection vulnerabilities.",
                    "correction": "Use JSON.parse() for data serialization or write an explicit lookup table.",
                    "example": "const data = JSON.parse(jsonString); // Safe parsing",
                    "teacher_explanation": "Never use eval() in JavaScript! It slows down the JavaScript engine and allows attackers to hijack user sessions.",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "eval() parses arbitrary strings as executable JavaScript.",
                    "how_it_affects_execution": "Opens direct XSS and code injection vulnerabilities.",
                    "suggested_correction": "Use JSON.parse() for data deserialization.",
                    "explanation": "eval() exposes runtime execution context."
                })

            # Stage 5: Security - innerHTML XSS
            if re.search(r"\.innerHTML\s*=", clean):
                col = clean.find(".innerHTML") + 1
                findings.append({
                    "title": "Security Defect: Direct DOM XSS via innerHTML Assignment (CWE-79)",
                    "stage": "Stage 5: Security analysis",
                    "layer": "Security",
                    "severity": "HIGH",
                    "line": idx,
                    "column": col,
                    "problem": "Assigning unescaped text directly into DOM .innerHTML.",
                    "location": f"Line {idx}, Column {col}",
                    "problematic_code": clean,
                    "reason": "Assigning strings to .innerHTML causes the browser to parse HTML tags and script elements.",
                    "impact": "Attackers can inject malicious script tags that execute in user sessions (Cross-Site Scripting).",
                    "correction": "Use .textContent for plain text or sanitize with DOMPurify.",
                    "example": "element.textContent = userMessage; // Safe plain text assignment",
                    "teacher_explanation": "If you only want to display text, always use .textContent instead of .innerHTML. That way, even if a user types <script>, the browser displays it as harmless text instead of running it!",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "Assigning unescaped strings to .innerHTML parses HTML and scripts.",
                    "how_it_affects_execution": "Allows attackers to execute scripts in user browser sessions.",
                    "suggested_correction": "Use .textContent for plain text.",
                    "explanation": "Direct DOM HTML injection bypasses content encoding."
                })

        return findings

    # =========================================================================
    # STAGE 1-5: C#, GO, RUST, RUBY, PHP, HTML5, CSS3 ANALYZERS
    # =========================================================================
    @classmethod
    def _analyze_csharp(cls, code: str) -> List[Dict[str, Any]]:
        findings = []
        for idx, line in enumerate(code.splitlines(), 1):
            clean = line.strip()
            if re.search(r"(?:SqlCommand|OleDbCommand).*\+.*(?:Request|txt|input|id)", clean, re.IGNORECASE):
                findings.append({
                    "title": "Security Defect: SQL Injection in C# SqlCommand (CWE-89)",
                    "stage": "Stage 5: Security analysis",
                    "layer": "Security",
                    "severity": "CRITICAL",
                    "line": idx,
                    "column": 1,
                    "problem": "Dynamic SQL query concatenated with string addition.",
                    "location": f"Line {idx}",
                    "problematic_code": clean,
                    "reason": "Unparameterized user input in SqlCommand allows parameter breakout.",
                    "impact": "Enables database compromise and arbitrary query execution.",
                    "correction": "Use SqlParameter parameters with parameterized SQL queries.",
                    "example": "cmd.Parameters.AddWithValue(\"@id\", userId);",
                    "teacher_explanation": "Always use parameterized SqlCommand queries with Parameters.AddWithValue so user input is treated strictly as data.",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "SQL concatenation allows SQL injection.",
                    "how_it_affects_execution": "Database compromise.",
                    "suggested_correction": "Use parameterized queries.",
                    "explanation": "Parameterized queries separate SQL structure from values."
                })
        return findings

    @classmethod
    def _analyze_go(cls, code: str) -> List[Dict[str, Any]]:
        findings = []
        for idx, line in enumerate(code.splitlines(), 1):
            clean = line.strip()
            if re.search(r"db\.(?:Query|Exec)\s*\(\s*fmt\.Sprintf", clean):
                findings.append({
                    "title": "Security Defect: SQL Injection via fmt.Sprintf in Go (CWE-89)",
                    "stage": "Stage 5: Security analysis",
                    "layer": "Security",
                    "severity": "CRITICAL",
                    "line": idx,
                    "column": 1,
                    "problem": "Formatting SQL queries using fmt.Sprintf instead of parameter placeholders.",
                    "location": f"Line {idx}",
                    "problematic_code": clean,
                    "reason": "fmt.Sprintf injects raw strings into SQL queries without escaping.",
                    "impact": "Allows SQL injection.",
                    "correction": "Use parameterized queries: db.Query(\"SELECT * FROM users WHERE id = ?\", id).",
                    "example": "row := db.QueryRow(\"SELECT name FROM users WHERE id = $1\", id)",
                    "teacher_explanation": "In Go database/sql, use positional arguments ($1, ?, etc.) rather than fmt.Sprintf.",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "fmt.Sprintf injects unescaped SQL.",
                    "how_it_affects_execution": "SQL injection vulnerability.",
                    "suggested_correction": "Use db.Query with parameter arguments.",
                    "explanation": "Parameterized queries prevent SQL injection."
                })
        return findings

    @classmethod
    def _analyze_rust(cls, code: str) -> List[Dict[str, Any]]:
        findings = []
        for idx, line in enumerate(code.splitlines(), 1):
            clean = line.strip()
            if re.search(r"\.unwrap\(\)", clean):
                findings.append({
                    "title": "Reliability Defect: Unhandled Result/Option .unwrap() Causes Panic",
                    "stage": "Stage 4: Runtime and reliability analysis",
                    "layer": "Runtime",
                    "severity": "MEDIUM",
                    "line": idx,
                    "column": clean.find(".unwrap()") + 1,
                    "problem": "Direct call to .unwrap() on Result or Option.",
                    "location": f"Line {idx}",
                    "problematic_code": clean,
                    "reason": "If the value is Err or None, .unwrap() immediately triggers a thread panic.",
                    "impact": "Abruptly aborts the application thread when unexpected input or IO failures occur.",
                    "correction": "Use '?' operator, match, or if-let for graceful error recovery.",
                    "example": "let val = my_func()?; // Propagate error cleanly",
                    "teacher_explanation": "In Rust, .unwrap() is like saying 'I bet my life this won't fail!' If it does fail, the program crashes immediately. Use the '?' operator or pattern matching instead.",
                    "confirmed_error": False,
                    "why_it_is_a_problem": ".unwrap() panics if Result is Err.",
                    "how_it_affects_execution": "Thread panic crashes process.",
                    "suggested_correction": "Use match or '?' operator.",
                    "explanation": "Idiomatic Rust prefers graceful error propagation."
                })
        return findings

    @classmethod
    def _analyze_ruby(cls, code: str) -> List[Dict[str, Any]]:
        findings = []
        for idx, line in enumerate(code.splitlines(), 1):
            clean = line.strip()
            if re.search(r"\beval\s*\(", clean) or re.search(r"`.*#\{.*\}.*`", clean):
                findings.append({
                    "title": "Security Defect: Arbitrary Command Execution in Ruby (CWE-95)",
                    "stage": "Stage 5: Security analysis",
                    "layer": "Security",
                    "severity": "CRITICAL",
                    "line": idx,
                    "column": 1,
                    "problem": "Dynamic eval or backtick shell execution with interpolated input.",
                    "location": f"Line {idx}",
                    "problematic_code": clean,
                    "reason": "String interpolation in shell commands allows command injection.",
                    "impact": "Remote code execution.",
                    "correction": "Use Open3.capture2 with separate argument arrays.",
                    "example": "Open3.capture2('ls', '-l')",
                    "teacher_explanation": "Backticks in Ruby run commands in the OS shell. Never put user variables inside backticks!",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "Dynamic execution allows code injection.",
                    "how_it_affects_execution": "Remote command execution.",
                    "suggested_correction": "Use Open3 without shell interpolation.",
                    "explanation": "Avoid raw backtick shell execution."
                })
        return findings

    @classmethod
    def _analyze_php(cls, code: str) -> List[Dict[str, Any]]:
        findings = []
        for idx, line in enumerate(code.splitlines(), 1):
            clean = line.strip()
            if re.search(r"\becho\s+\$_(?:GET|POST|REQUEST)\[", clean):
                findings.append({
                    "title": "Security Defect: Reflected XSS via Direct Echo of Request Superglobal (CWE-79)",
                    "stage": "Stage 5: Security analysis",
                    "layer": "Security",
                    "severity": "CRITICAL",
                    "line": idx,
                    "column": clean.find("echo") + 1,
                    "problem": "Directly printing request parameters with echo without HTML escaping.",
                    "location": f"Line {idx}",
                    "problematic_code": clean,
                    "reason": "Untrusted request data is sent directly to the browser DOM.",
                    "impact": "Allows attackers to inject malicious <script> tags to hijack user cookies (XSS).",
                    "correction": "Wrap the output in htmlspecialchars($data, ENT_QUOTES, 'UTF-8').",
                    "example": "echo htmlspecialchars($_GET['name'], ENT_QUOTES, 'UTF-8');",
                    "teacher_explanation": "Never echo raw user inputs! Always wrap them in htmlspecialchars() so HTML tags are converted to safe plain text entities.",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "Directly echoing untrusted superglobals creates XSS.",
                    "how_it_affects_execution": "Allows script injection in client browsers.",
                    "suggested_correction": "Use htmlspecialchars($var, ENT_QUOTES, 'UTF-8').",
                    "explanation": "Request data rendered into response streams creates XSS."
                })
        return findings

    @classmethod
    def _analyze_html(cls, code: str) -> List[Dict[str, Any]]:
        findings = []
        try:
            from app.services.compiler_finder import validate_html_code
            val_result = validate_html_code(code)
            for err in val_result.get("errors", []):
                ln = err.get("line", 1)
                col = err.get("col", 1)
                msg = err.get("message", "HTML Structural Defect")
                findings.append({
                    "title": f"Syntax Defect: {msg}",
                    "stage": "Stage 1: Syntax checking",
                    "layer": "Syntax",
                    "severity": err.get("severity", "CRITICAL"),
                    "line": ln,
                    "column": col,
                    "problem": f"W3C HTML5 DOM Specification violation: {msg}",
                    "location": f"Line {ln}, Column {col}",
                    "problematic_code": f"HTML Diagnostic at Line {ln}",
                    "reason": "Tags are unclosed, mismatched, or violate HTML5 nesting hierarchy.",
                    "impact": "Browser layout engines enter quirks mode, producing broken responsive layouts.",
                    "correction": "Ensure all tags are properly closed and balanced.",
                    "example": "<div>\n    <p>Content</p>\n</div>",
                    "teacher_explanation": "Every opening HTML tag must be closed in reverse order of how it was opened (Last In, First Out).",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "Violates W3C HTML5 specification.",
                    "how_it_affects_execution": "Forces browser rendering engines into quirks mode.",
                    "suggested_correction": "Close or balance opening and closing tags properly.",
                    "explanation": msg
                })
        except Exception:
            pass

        for idx, line in enumerate(code.splitlines(), 1):
            clean = line.strip()
            if re.search(r"""(?:href|src)\s*=\s*['"]\s*javascript:""", clean, re.IGNORECASE):
                findings.append({
                    "title": "Security Defect: Inline javascript: URI Scheme (XSS Risk) (CWE-79)",
                    "stage": "Stage 5: Security analysis",
                    "layer": "Security",
                    "severity": "HIGH",
                    "line": idx,
                    "column": clean.lower().find("javascript:") + 1,
                    "problem": "Using javascript: pseudo-protocol in href or src attributes.",
                    "location": f"Line {idx}",
                    "problematic_code": clean,
                    "reason": "Inline script execution violates modern Content Security Policies (CSP).",
                    "impact": "Enables DOM XSS if user-controlled links or attributes are reflected.",
                    "correction": "Bind click events using JavaScript addEventListener instead of inline URIs.",
                    "example": "<button id='myBtn'>Click Me</button>\n<script>\ndocument.getElementById('myBtn').addEventListener('click', handler);\n</script>",
                    "teacher_explanation": "Don't put JavaScript code inside HTML links (href='javascript:...'). Keep your HTML structure and JavaScript behavior cleanly separated!",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "'javascript:' URI scheme executes unverified script.",
                    "how_it_affects_execution": "Enables Cross-Site Scripting (XSS).",
                    "suggested_correction": "Bind event listeners via JavaScript addEventListener.",
                    "explanation": "Inline script execution violates CSP."
                })

        return findings

    @classmethod
    def _analyze_css(cls, code: str) -> List[Dict[str, Any]]:
        findings = []
        try:
            from app.services.compiler_finder import validate_css_code
            val_result = validate_css_code(code)
            for err in val_result.get("errors", []):
                ln = err.get("line", 1)
                col = err.get("col", 1)
                msg = err.get("message", "CSS Declaration Error")
                findings.append({
                    "title": f"Syntax Defect: {msg}",
                    "stage": "Stage 1: Syntax checking",
                    "layer": "Syntax",
                    "severity": err.get("severity", "CRITICAL"),
                    "line": ln,
                    "column": col,
                    "problem": f"CSS syntax error: {msg}",
                    "location": f"Line {ln}, Column {col}",
                    "problematic_code": f"CSS Declaration at Line {ln}",
                    "reason": "Violates CSS3 syntax grammar (e.g. missing semicolon or unclosed block).",
                    "impact": "Browser CSS parsers drop the invalid declaration or fail to apply subsequent rules.",
                    "correction": "Ensure property declarations end with ';' and rule blocks close with '}'.",
                    "example": ".card {\n    color: #333;\n    margin: 10px;\n}",
                    "teacher_explanation": "In CSS, every property value must end with a semicolon ';', and every selector block must open with '{' and close with '}'.",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "Violates CSS3 grammar rules.",
                    "how_it_affects_execution": "Browser drops invalid rules.",
                    "suggested_correction": "Ensure semicolons and braces are balanced.",
                    "explanation": msg
                })
        except Exception:
            pass

        for idx, line in enumerate(code.splitlines(), 1):
            clean = line.strip()
            if re.search(r"@import\s+(?:url\(|['\"])", clean):
                findings.append({
                    "title": "Performance Defect: Blocking @import In Stylesheet",
                    "stage": "Stage 4: Runtime and reliability analysis",
                    "layer": "Performance",
                    "severity": "MEDIUM",
                    "line": idx,
                    "column": clean.find("@import") + 1,
                    "problem": "Using @import inside a CSS stylesheet.",
                    "location": f"Line {idx}",
                    "problematic_code": clean,
                    "reason": "@import causes serial HTTP requests rather than parallel downloads.",
                    "impact": "Delays page rendering and increases Largest Contentful Paint (LCP).",
                    "correction": "Use HTML <link rel='stylesheet'> tags in the document <head> instead.",
                    "example": "<link rel='stylesheet' href='theme.css'>",
                    "teacher_explanation": "Using @import inside CSS is like waiting in one line at a store, then being sent to another line! <link> tags in HTML allow the browser to download all stylesheets at the same time.",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "@import causes serial HTTP request chains.",
                    "how_it_affects_execution": "Increases Largest Contentful Paint (LCP).",
                    "suggested_correction": "Use HTML <link rel='stylesheet'> tags.",
                    "explanation": "Browser cannot initiate download until parent CSS is parsed."
                })

        return findings

    # =========================================================================
    # GENERIC ANALYSIS (Hardcoded Secrets, Nested Loops)
    # =========================================================================
    @classmethod
    def _analyze_generic(cls, code: str, language: str) -> List[Dict[str, Any]]:
        findings = []
        lines = code.split("\n")

        # Stage 5: Security - Hardcoded Credentials / Secrets
        secret_pattern = re.compile(
            r"""(?i)(?:password|secret|api_key|token|auth_token|private_key)\s*[:=]\s*['"][a-zA-Z0-9_\-\.\/+=]{8,}['"]"""
        )
        for idx, line in enumerate(lines, 1):
            if secret_pattern.search(line) and not re.search(r"(?:getenv|environ|process\.env|os\.getenv|config)", line):
                findings.append({
                    "title": "Security Defect: Hardcoded Credential / Secret in Source Code (CWE-798)",
                    "stage": "Stage 5: Security analysis",
                    "layer": "Security",
                    "severity": "HIGH",
                    "line": idx,
                    "column": 1,
                    "problem": "Sensitive secret, password, or API key hardcoded directly in source code.",
                    "location": f"Line {idx}",
                    "problematic_code": line.strip(),
                    "reason": "Hardcoded credentials are committed to version control and visible to anyone with code access.",
                    "impact": "Exposes infrastructure, databases, and APIs to unauthorized access and security breaches.",
                    "correction": "Load credentials from environment variables or a secret vault.",
                    "example": "# Python example:\nimport os\napi_key = os.getenv('API_KEY')",
                    "teacher_explanation": "Never hardcode passwords or API keys in source files! Keep them in a separate .env file that is added to your .gitignore so it is never committed to GitHub.",
                    "confirmed_error": True,
                    "why_it_is_a_problem": "Sensitive credentials committed to code are exposed to unauthorized access.",
                    "how_it_affects_execution": "Attackers can compromise infrastructure and third-party services.",
                    "suggested_correction": "Store credentials in environment variables.",
                    "explanation": "Credentials in plaintext violate secret management best practices."
                })

        # Stage 4: Performance - Nested Loops O(N^2)
        nested_loop = re.compile(r"(?:for|while)\s*\(?.*(?::|\{)[\s\S]*?(?:for|while)\s*\(?", re.MULTILINE)
        if nested_loop.search(code):
            findings.append({
                "title": "Performance Defect: Nested Iteration with Quadratic Complexity O(N^2)",
                "stage": "Stage 4: Runtime and reliability analysis",
                "layer": "Performance",
                "severity": "MEDIUM",
                "line": None,
                "column": None,
                "problem": "Multiple nested loops executing over data collections.",
                "location": "Loop construct",
                "problematic_code": "Nested for/while loop",
                "reason": "Inner loop executes completely for every single iteration of the outer loop.",
                "impact": "Execution time grows quadratically (N^2), causing high CPU usage and UI freezes on larger datasets.",
                "correction": "Use hash-sets, dictionaries/maps, or pre-indexing to achieve O(N) linear time.",
                "example": "# Pre-build a set for O(1) lookups instead of nested loop:\nlookup_set = set(list_b)\nfor item in list_a:\n    if item in lookup_set: ...",
                "teacher_explanation": "If an outer loop runs 10,000 times and an inner loop runs 10,000 times, that is 100,000,000 operations! Using a hash-set or dictionary can reduce that to just 20,000 operations.",
                "confirmed_error": False,
                "why_it_is_a_problem": "Multiple nested loops execute with quadratic time complexity.",
                "how_it_affects_execution": "Degrades exponentially on large datasets.",
                "suggested_correction": "Use hash maps or lookup sets for O(N).",
                "explanation": "Outer loop multiplied by inner loop yields polynomial work."
            })

        return findings

    # =========================================================================
    # REAL COMPILER DIAGNOSTICS INTEGRATION
    # =========================================================================
    @classmethod
    def _check_real_compiler_diagnostics(cls, code: str, language: str) -> List[Dict[str, Any]]:
        """
        Runs real compiler syntax-only checks if GCC/G++ or javac are available on the host system.
        Never invents compiler diagnostics; captures real stderr and line numbers.
        """
        findings = []
        lang = language.lower()

        if lang in ("c", "c++"):
            compiler = "g++" if lang == "c++" else "gcc"
            from app.services.compiler_finder import resolve_binary
            bin_path = resolve_binary(compiler)
            if bin_path and os.path.isfile(bin_path):
                suffix = ".cpp" if lang == "c++" else ".c"
                try:
                    with tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False) as tf:
                        tf.write(code)
                        temp_path = tf.name

                    cmd = [bin_path, "-fsyntax-only", "-Wall", temp_path]
                    res = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
                    stderr = res.stderr or ""

                    # Parse gcc/g++ error output: temp_path:line:col: error: message
                    pattern = re.compile(r":(\d+):(\d+):\s*(error|fatal error):\s*(.+)")
                    for match in pattern.finditer(stderr):
                        ln = int(match.group(1))
                        col = int(match.group(2))
                        err_text = match.group(4).strip()
                        findings.append({
                            "title": f"Compiler Error: {err_text}",
                            "stage": "Stage 1: Syntax checking",
                            "layer": "Syntax",
                            "severity": "CRITICAL",
                            "line": ln,
                            "column": col,
                            "problem": f"Actual {compiler.upper()} compiler diagnostic: {err_text}",
                            "location": f"Line {ln}, Column {col}",
                            "problematic_code": code.splitlines()[ln - 1].strip() if 0 <= ln - 1 < len(code.splitlines()) else "",
                            "reason": f"Violates {lang.upper()} compilation grammar verified by {compiler}.",
                            "impact": "Halts compilation; executable binary cannot be generated.",
                            "correction": f"Fix syntax on line {ln}: {err_text}",
                            "example": f"# Line {ln}: Check syntax",
                            "teacher_explanation": f"The real {compiler.upper()} compiler detected an error here: '{err_text}'. Fix this line to allow compilation to succeed.",
                            "confirmed_error": True,
                            "why_it_is_a_problem": f"Compiler rejected code: {err_text}",
                            "how_it_affects_execution": "Halts compilation.",
                            "suggested_correction": f"Review line {ln}.",
                            "explanation": err_text
                        })
                except Exception:
                    pass
                finally:
                    if 'temp_path' in locals() and os.path.exists(temp_path):
                        try:
                            os.remove(temp_path)
                        except OSError:
                            pass

        return findings

    # =========================================================================
    # DEBUGGING INTELLIGENCE: ROOT CAUSE & CASCADING ORDERING
    # =========================================================================
    @classmethod
    def _analyze_root_causes_and_cascades(
        cls, findings: List[Dict[str, Any]], code: str, language: str
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """
        Examines all detected findings:
        1. Identifies the earliest likely root cause.
        2. Detects cascading consequences (e.g., syntax errors below an unclosed brace).
        3. Prioritizes errors that prevent compilation or execution.
        4. Assigns correct fixing order (Fix Priority #1, #2, etc.).
        """
        if not findings:
            return {
                "has_multiple_errors": False,
                "earliest_root_cause": None,
                "explanation": "Code has no detected errors.",
                "cascading_effects": [],
                "recommended_fixing_order": []
            }, []

        # Sorting key for fix order:
        # Priority: Syntax (1) -> Semantic (2) -> Logical/Runtime (3) -> Security (4) -> Performance (5)
        # Tie-breaker: earliest line number
        def sort_key(f):
            layer = f.get("layer", "Logical")
            layer_rank = {
                "Syntax": 1,
                "Semantic": 2,
                "Runtime": 3,
                "Logical": 3,
                "Security": 4,
                "Performance": 5,
            }.get(layer, 3)
            line = f.get("line") or 999999
            return (layer_rank, line)

        sorted_findings = sorted(findings, key=sort_key)

        # Mark root causes and cascading consequences
        ordered_findings = []
        root_cause_finding = sorted_findings[0]
        root_cause_line = root_cause_finding.get("line")

        cascading_notes = []
        fixing_order_steps = []

        for idx, f in enumerate(sorted_findings, 1):
            f_copy = dict(f)
            f_copy["fix_order"] = idx

            if idx == 1:
                f_copy["is_root_cause"] = True
                f_copy["is_consequence"] = False
                f_copy["cascading_explanation"] = "Earliest root cause. Resolving this should be your first priority."
                loc = f"Line {f_copy['line']}" if f_copy.get("line") else "Source"
                fixing_order_steps.append(f"Step 1 (Root Cause): Resolve {f_copy.get('title')} at {loc}.")
            else:
                # Determine if this error is a cascading consequence
                is_consequence = False
                cascade_msg = "Independent defect to fix in sequence."

                if root_cause_finding.get("layer") == "Syntax" and f_copy.get("layer") in ("Syntax", "Semantic"):
                    is_consequence = True
                    cascade_msg = f"Likely a cascading consequence of the syntax error at Line {root_cause_line}. Fixing Line {root_cause_line} may clear this error automatically."
                    cascading_notes.append(f"Line {f_copy.get('line') or '?'}: {f_copy.get('title')} may be caused by the earlier syntax defect at Line {root_cause_line}.")

                f_copy["is_root_cause"] = False
                f_copy["is_consequence"] = is_consequence
                f_copy["cascading_explanation"] = cascade_msg
                loc = f"Line {f_copy['line']}" if f_copy.get("line") else "Source"
                fixing_order_steps.append(f"Step {idx}: Fix {f_copy.get('title')} at {loc}.")

            ordered_findings.append(f_copy)

        root_summary = {
            "has_multiple_errors": len(ordered_findings) > 1,
            "earliest_root_cause": f"Line {root_cause_finding.get('line') or 1}: {root_cause_finding.get('title')}",
            "explanation": f"The primary blocker is {root_cause_finding.get('title')}. It prevents normal execution or compilation and should be corrected before addressing secondary issues.",
            "cascading_effects": cascading_notes,
            "recommended_fixing_order": fixing_order_steps
        }

        return root_summary, ordered_findings

    # =========================================================================
    # 100-POINT TRANSPARENT RUBRIC SCORING ENGINE
    # =========================================================================
    @classmethod
    def _calculate_rubric(
        cls,
        code: str,
        findings: List[Dict[str, Any]],
        language: str,
        root_cause_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculates transparent, evidence-based score out of 100 across 5 canonical categories:
        1. Correctness and logic: 30
        2. Code quality and maintainability: 20
        3. Reliability and error handling: 15
        4. Security: 20
        5. Performance and optimization: 15
        Total: 100
        """
        categories = {
            "Correctness and logic": {
                "max": 30,
                "deductions": [],
                "recommended_improvement": "Ensure full syntax validity and correct boundary logic."
            },
            "Code quality and maintainability": {
                "max": 20,
                "deductions": [],
                "recommended_improvement": "Adhere to standard identifier naming conventions and modular design."
            },
            "Reliability and error handling": {
                "max": 15,
                "deductions": [],
                "recommended_improvement": "Validate external inputs and catch specific exceptions gracefully."
            },
            "Security": {
                "max": 20,
                "deductions": [],
                "recommended_improvement": "Use parameterized queries and avoid dangerous dynamic execution."
            },
            "Performance and optimization": {
                "max": 15,
                "deductions": [],
                "recommended_improvement": "Optimize algorithmic complexity and replace nested quadratic loops."
            },
        }

        penalty_map = {
            "CRITICAL": 12.0,
            "HIGH": 7.0,
            "MEDIUM": 4.0,
            "LOW": 2.0,
            "INFO": 1.0,
        }

        layer_category_map = {
            "Syntax": "Correctness and logic",
            "Semantic": "Correctness and logic",
            "Logical": "Correctness and logic",
            "Runtime": "Reliability and error handling",
            "Security": "Security",
            "Performance": "Performance and optimization",
        }

        # Track problems by line+title to avoid double deductions for the same underlying issue
        seen_deduction_keys = set()

        for f in findings:
            layer = f.get("layer", "Logical")
            cat_name = layer_category_map.get(layer, "Code quality and maintainability")
            sev = f.get("severity", "MEDIUM").upper()
            title_lower = str(f.get("title", "")).lower()

            deduction_key = f"{f.get('line')}:{title_lower[:25]}"
            if deduction_key in seen_deduction_keys:
                continue
            seen_deduction_keys.add(deduction_key)

            if layer == "Syntax" or "syntaxerror" in title_lower or "syntax" in title_lower:
                penalty = 30.0  # Fatal syntax prevents correctness entirely
            else:
                penalty = penalty_map.get(sev, 3.0)

            reason_text = f.get("why_it_is_a_problem") or f.get("problem") or f.get("explanation", "")
            categories[cat_name]["deductions"].append({
                "title": f.get("title"),
                "severity": sev,
                "layer": layer,
                "line": f.get("line"),
                "column": f.get("column"),
                "code": f.get("problematic_code", ""),
                "points_deducted": penalty,
                "reason": reason_text,
                "correction": f.get("correction", "")
            })

            # Update recommended improvement for this category based on finding
            if f.get("correction"):
                categories[cat_name]["recommended_improvement"] = f.get("correction")

        category_scores = {}
        total_awarded = 0.0

        for cat, data in categories.items():
            max_marks = data["max"]
            total_deductions = sum(d["points_deducted"] for d in data["deductions"])
            awarded = max(0.0, round(max_marks - total_deductions, 1))

            category_scores[cat] = {
                "max_marks": max_marks,
                "marks_awarded": awarded,
                "marks_deducted": round(total_deductions, 1),
                "deductions_total": round(total_deductions, 1),
                "deductions": data["deductions"],
                "recommended_improvement": data["recommended_improvement"] if data["deductions"] else "No defects identified; code satisfies all requirements in this category."
            }
            total_awarded += awarded

        overall_score = int(round(total_awarded))

        if overall_score >= 95:
            grade = "A+"
        elif overall_score >= 85:
            grade = "A"
        elif overall_score >= 70:
            grade = "B"
        elif overall_score >= 55:
            grade = "C"
        elif overall_score >= 40:
            grade = "D"
        else:
            grade = "F"

        strengths = []
        weaknesses = []

        for cat, data in category_scores.items():
            if data["marks_awarded"] == data["max_marks"]:
                strengths.append(f"Full marks in {cat} ({data['marks_awarded']}/{data['max_marks']} marks).")
            elif data["marks_awarded"] < data["max_marks"] * 0.7:
                weaknesses.append(f"{cat} deductions total -{data['marks_deducted']} marks: {data['recommended_improvement']}")

        if not strengths:
            strengths.append(f"Source code submitted and parsed in {language}.")
        if not weaknesses and findings:
            weaknesses.append("Minor improvements recommended in documentation or exception handling.")
        elif not weaknesses:
            weaknesses.append("No critical defects detected in this submission.")

        priority_improvements = []
        for f in findings:
            if f.get("severity") in ("CRITICAL", "HIGH"):
                line_str = f" (Line {f['line']})" if f.get("line") else ""
                priority_improvements.append(f"Fix {f['title']}{line_str}: {f.get('correction') or f.get('suggested_correction', '')}")

        if not priority_improvements:
            priority_improvements.append("Adhere to standard clean code and idiomatic formatting conventions.")

        return {
            "overall_score": overall_score,
            "grade": grade,
            "line_count": len(code.splitlines()),
            "char_count": len(code),
            "full_file_analyzed": True,
            "categories": category_scores,
            "findings": findings,
            "root_cause_analysis": root_cause_analysis,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "priority_improvements": priority_improvements,
            "language": language
        }

    @classmethod
    def _empty_code_response(cls, language: str) -> Dict[str, Any]:
        """Provides a structured response when submitted code is empty."""
        return {
            "overall_score": 0,
            "grade": "F",
            "line_count": 0,
            "char_count": 0,
            "full_file_analyzed": True,
            "categories": {
                "Correctness and logic": {"max_marks": 30, "marks_awarded": 0, "marks_deducted": 30, "deductions": [{"reason": "Empty code submitted", "points_deducted": 30}], "recommended_improvement": "Submit valid source code."},
                "Code quality and maintainability": {"max_marks": 20, "marks_awarded": 0, "marks_deducted": 20, "deductions": [], "recommended_improvement": "Submit valid source code."},
                "Reliability and error handling": {"max_marks": 15, "marks_awarded": 0, "marks_deducted": 15, "deductions": [], "recommended_improvement": "Submit valid source code."},
                "Security": {"max_marks": 20, "marks_awarded": 0, "marks_deducted": 20, "deductions": [], "recommended_improvement": "Submit valid source code."},
                "Performance and optimization": {"max_marks": 15, "marks_awarded": 0, "marks_deducted": 15, "deductions": [], "recommended_improvement": "Submit valid source code."}
            },
            "findings": [{
                "title": "Empty Submission",
                "stage": "Stage 1: Syntax checking",
                "layer": "Syntax",
                "severity": "CRITICAL",
                "line": 1,
                "column": 1,
                "problem": "No source code was provided for review.",
                "location": "Line 1",
                "problematic_code": "",
                "reason": "Source code text is empty.",
                "impact": "System cannot analyze or execute an empty file.",
                "correction": "Type or paste valid code into the editor.",
                "example": "print('Hello, World!')",
                "teacher_explanation": "Please provide some code so I can help you learn and improve!",
                "confirmed_error": True,
                "why_it_is_a_problem": "Code is empty.",
                "how_it_affects_execution": "Nothing to execute.",
                "suggested_correction": "Provide code.",
                "explanation": "Cannot analyze empty code."
            }],
            "root_cause_analysis": {
                "has_multiple_errors": False,
                "earliest_root_cause": "Empty submission",
                "explanation": "No code provided.",
                "cascading_effects": [],
                "recommended_fixing_order": ["Enter code in editor."]
            },
            "strengths": [],
            "weaknesses": ["Empty submission"],
            "priority_improvements": ["Paste code into editor"],
            "language": language
        }
