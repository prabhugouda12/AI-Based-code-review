import re

with open("static/js/main.js", "r", encoding="utf-8") as f:
    text = f.read()

# Let's inspect where functions are defined and if their braces match
# Remove comments and strings safely
cleaned = []
i = 0
n = len(text)
in_string = None
escape = False
in_line_comment = False
in_block_comment = False

while i < n:
    ch = text[i]
    next_ch = text[i+1] if i + 1 < n else ""
    
    if in_line_comment:
        if ch == "\n":
            in_line_comment = False
            cleaned.append(ch)
        i += 1
        continue
        
    if in_block_comment:
        if ch == "*" and next_ch == "/":
            in_block_comment = False
            i += 2
            continue
        i += 1
        continue
        
    if in_string:
        if escape:
            escape = False
        elif ch == "\\":
            escape = True
        elif ch == in_string:
            in_string = None
        i += 1
        continue
        
    if ch == "/" and next_ch == "/":
        in_line_comment = True
        i += 2
        continue
        
    if ch == "/" and next_ch == "*":
        in_block_comment = True
        i += 2
        continue
        
    if ch in ('"', "'", "`"):
        in_string = ch
        i += 1
        continue
        
    cleaned.append(ch)
    i += 1

cleaned_text = "".join(cleaned)
# Track braces and parens line by line
stack = []
paren_stack = []

for line_no, line in enumerate(text.splitlines(), 1):
    pass

# Check cleaned stack
stack = []
for idx, ch in enumerate(cleaned_text):
    if ch in ("{", "(", "["):
        stack.append((ch, idx))
    elif ch in ("}", ")", "]"):
        if not stack:
            print(f"Excess closing '{ch}' at char {idx}")
        else:
            open_ch, open_idx = stack.pop()
            expected = {"}": "{", ")": "(", "]": "["}[ch]
            if open_ch != expected:
                line_no = text[:open_idx].count("\n") + 1
                curr_line = text[:idx].count("\n") + 1
                print(f"Mismatch: open '{open_ch}' at line {line_no} vs close '{ch}' at line {curr_line}")
                break

if stack:
    print(f"Unclosed {len(stack)} tokens:")
    for op, pos in stack[-10:]:
        ln = text[:pos].count("\n") + 1
        snippet = text[pos:pos+50].replace("\n", " ")
        print(f"  Unclosed '{op}' at line {ln}: {snippet}")
