import ast

code = """
def process_data():
    return 42
    print("Unreachable statement")
"""

tree = ast.parse(code)
findings = []

def check_body(body):
    terminal = False
    for stmt in body:
        if terminal:
            ln = getattr(stmt, "lineno", 1)
            findings.append(f"Unreachable at line {ln}")
        if isinstance(stmt, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
            terminal = True

for node in ast.walk(tree):
    if hasattr(node, "body") and isinstance(node.body, list):
        check_body(node.body)
    if hasattr(node, "orelse") and isinstance(node.orelse, list):
        check_body(node.orelse)

print("Unreachable findings:", findings)
