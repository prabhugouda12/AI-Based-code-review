import ast
import builtins

code = """
def process_data(items, cache=[]):
    x = 5
    if x is 5:
        print("x is 5")
    result = 10 / 0
    for i in range(len(items) + 1):
        print(items[i])
    f = open("test.txt")
    y = undefined_var + 2
    return result
    print("Unreachable statement")
"""

tree = ast.parse(code)
lines = code.split("\n")
findings = []

# Scope analysis for undefined variables
builtin_names = set(dir(builtins))
defined_names = set(builtin_names)
defined_names.update(["self", "cls", "__name__", "__file__", "__doc__"])

# First pass: collect global/module level definitions
for node in ast.iter_child_nodes(tree):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        defined_names.add(node.name)
    elif isinstance(node, ast.Import):
        for alias in node.names:
            defined_names.add(alias.asname or alias.name)
    elif isinstance(node, ast.ImportFrom):
        for alias in node.names:
            defined_names.add(alias.asname or alias.name)
    elif isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name):
                defined_names.add(target.id)

def check_block_statements(body):
    terminal_hit = False
    for stmt in body:
        if terminal_hit:
            ln = getattr(stmt, "lineno", 1)
            col = getattr(stmt, "col_offset", 0) + 1
            findings.append({
                "title": "Unreachable Code Detected",
                "layer": "Semantic",
                "severity": "MEDIUM",
                "line": ln,
                "column": col,
                "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                "why_it_is_a_problem": "Statement occurs after a terminal return/raise/break/continue in the same block.",
                "how_it_affects_execution": "This statement will never be executed at runtime.",
                "suggested_correction": "Remove dead code or move it before the return/raise/break statement.",
                "explanation": "Execution flow exits the block before this instruction can be evaluated.",
                "confirmed_error": True
            })
        if isinstance(stmt, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
            terminal_hit = True
        
        # Recurse for compound statements
        for child in ast.iter_child_nodes(stmt):
            if hasattr(child, "body") and isinstance(child.body, list):
                check_block_statements(child.body)
            if hasattr(child, "orelse") and isinstance(child.orelse, list):
                check_block_statements(child.orelse)

check_block_statements(tree.body)

class CodeVisitor(ast.NodeVisitor):
    def __init__(self):
        self.scope_stack = [set(defined_names)]

    def visit_FunctionDef(self, node):
        local_scope = set(self.scope_stack[-1])
        # Function name
        local_scope.add(node.name)
        # Arguments
        for arg in node.args.args:
            local_scope.add(arg.arg)
        for arg in node.args.kwonlyargs:
            local_scope.add(arg.arg)
        if node.args.vararg:
            local_scope.add(node.args.vararg.arg)
        if node.args.kwarg:
            local_scope.add(node.args.kwarg.arg)

        # Mutable default parameter
        for default in node.args.defaults + node.args.kw_defaults:
            if default and isinstance(default, (ast.List, ast.Dict, ast.Set)):
                ln = getattr(default, "lineno", node.lineno)
                col = getattr(default, "col_offset", 0) + 1
                findings.append({
                    "title": "Mutable Default Parameter in Function Definition",
                    "layer": "Logical",
                    "severity": "HIGH",
                    "line": ln,
                    "column": col,
                    "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                    "why_it_is_a_problem": "Default arguments are evaluated once at function definition time, not on every call.",
                    "how_it_affects_execution": "Mutations to the default collection persist across subsequent calls, causing shared state bugs.",
                    "suggested_correction": "Use param=None as default and initialize 'param = []' inside the function body.",
                    "explanation": "Python default parameter expressions are bound once at module import.",
                    "confirmed_error": True
                })

        self.scope_stack.append(local_scope)
        self.generic_visit(node)
        self.scope_stack.pop()

    def visit_Assign(self, node):
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.scope_stack[-1].add(target.id)
            elif isinstance(target, ast.Tuple):
                for elt in target.elts:
                    if isinstance(elt, ast.Name):
                        self.scope_stack[-1].add(elt.id)
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        if isinstance(node.target, ast.Name):
            self.scope_stack[-1].add(node.target.id)
        self.generic_visit(node)

    def visit_For(self, node):
        if isinstance(node.target, ast.Name):
            self.scope_stack[-1].add(node.target.id)
        self.generic_visit(node)

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            if node.id not in self.scope_stack[-1]:
                ln = getattr(node, "lineno", 1)
                col = getattr(node, "col_offset", 0) + 1
                findings.append({
                    "title": f"Undefined Variable '{node.id}' (NameError)",
                    "layer": "Semantic",
                    "severity": "CRITICAL",
                    "line": ln,
                    "column": col,
                    "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                    "why_it_is_a_problem": f"The variable '{node.id}' is referenced before it is assigned or imported.",
                    "how_it_affects_execution": f"Execution will abort with NameError: name '{node.id}' is not defined.",
                    "suggested_correction": f"Define or assign '{node.id}' before this line, or verify spelling.",
                    "explanation": f"Identifier '{node.id}' was not found in local, enclosing, or built-in scope.",
                    "confirmed_error": True
                })
        self.generic_visit(node)

    def visit_BinOp(self, node):
        # Division by zero
        if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
            if isinstance(node.right, ast.Constant) and node.right.value == 0:
                ln = getattr(node, "lineno", 1)
                col = getattr(node, "col_offset", 0) + 1
                findings.append({
                    "title": "Division by Zero (ZeroDivisionError)",
                    "layer": "Runtime",
                    "severity": "CRITICAL",
                    "line": ln,
                    "column": col,
                    "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                    "why_it_is_a_problem": "Division or modulo by zero is an invalid mathematical operation.",
                    "how_it_affects_execution": "Raises ZeroDivisionError immediately at runtime, halting execution.",
                    "suggested_correction": "Ensure denominator is non-zero with a check (e.g., if divisor != 0:).",
                    "explanation": "Attempted division or modulo by literal constant 0.",
                    "confirmed_error": True
                })
        self.generic_visit(node)

    def visit_Compare(self, node):
        # Identity comparison 'is' with literal constant
        for op, comp in zip(node.ops, node.comparators):
            if isinstance(op, (ast.Is, ast.IsNot)):
                # If either side is a constant and not None
                if (isinstance(node.left, ast.Constant) and node.left.value is not None) or \
                   (isinstance(comp, ast.Constant) and comp.value is not None):
                    ln = getattr(node, "lineno", 1)
                    col = getattr(node, "col_offset", 0) + 1
                    findings.append({
                        "title": "Identity Comparison 'is' Used on Literal Value",
                        "layer": "Logical",
                        "severity": "MEDIUM",
                        "line": ln,
                        "column": col,
                        "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                        "why_it_is_a_problem": "The 'is' operator tests object identity (memory address), not value equality.",
                        "how_it_affects_execution": "Can yield unpredictable False results across Python versions or non-cached values.",
                        "suggested_correction": "Use '==' or '!=' to compare literal values instead of 'is' / 'is not'.",
                        "explanation": "'is' should only be used for singleton comparisons like 'is None' or 'is True'.",
                        "confirmed_error": True
                    })
        self.generic_visit(node)

    def visit_Call(self, node):
        # Off-by-one: range(len(...) + 1)
        if isinstance(node.func, ast.Name) and node.func.id == "range":
            for arg in node.args:
                if isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Add):
                    is_len = (isinstance(arg.left, ast.Call) and isinstance(arg.left.func, ast.Name) and arg.left.func.id == "len") or \
                             (isinstance(arg.right, ast.Call) and isinstance(arg.right.func, ast.Name) and arg.right.func.id == "len")
                    is_one = (isinstance(arg.left, ast.Constant) and arg.left.value == 1) or \
                             (isinstance(arg.right, ast.Constant) and arg.right.value == 1)
                    if is_len and is_one:
                        ln = getattr(node, "lineno", 1)
                        col = getattr(node, "col_offset", 0) + 1
                        findings.append({
                            "title": "Off-By-One Indexing in range(len(...) + 1)",
                            "layer": "Logical",
                            "severity": "HIGH",
                            "line": ln,
                            "column": col,
                            "problematic_code": lines[ln - 1].strip() if ln - 1 < len(lines) else "",
                            "why_it_is_a_problem": "Iterating up to len(sequence) + 1 exceeds the maximum valid index (len - 1).",
                            "how_it_affects_execution": "Will throw IndexError: list index out of range when indexing sequence[i].",
                            "suggested_correction": "Use range(len(items)) or iterate directly with 'for item in items:'.",
                            "explanation": "Zero-indexed sequences in Python have valid indices from 0 to len-1.",
                            "confirmed_error": True
                        })
        # Unclosed file: open() without with
        if isinstance(node.func, ast.Name) and node.func.id == "open":
            # Check if this node is inside a with block
            ln = getattr(node, "lineno", 1)
            line_str = lines[ln - 1] if ln - 1 < len(lines) else ""
            if "with " not in line_str:
                col = getattr(node, "col_offset", 0) + 1
                findings.append({
                    "title": "Unclosed File Descriptor (open() without 'with')",
                    "layer": "Security",
                    "severity": "MEDIUM",
                    "line": ln,
                    "column": col,
                    "problematic_code": line_str.strip(),
                    "why_it_is_a_problem": "Opening files without a context manager risks leaking OS file descriptors.",
                    "how_it_affects_execution": "Can cause ResourceWarning, file locks on Windows, and descriptor exhaustion under load.",
                    "suggested_correction": "Use a context manager: 'with open(...) as f:'.",
                    "explanation": "Using 'with' guarantees the file is closed even if an exception occurs.",
                    "confirmed_error": True
                })
        self.generic_visit(node)

visitor = CodeVisitor()
visitor.visit(tree)

print(f"Total findings: {len(findings)}")
for idx, f in enumerate(findings, 1):
    print(f"[{idx}] Layer: {f['layer']} | {f['severity']} | Line {f['line']}, Col {f['column']}: {f['title']}")
