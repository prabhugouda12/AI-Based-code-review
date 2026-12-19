with open("static/js/main.js", "r", encoding="utf-8") as f:
    text = f.read()

stack = []
lines = text.splitlines()

# Simple tokenizer removing strings and comments
i = 0
n = len(text)
in_str = None
esc = False
in_line = False
in_block = False

while i < n:
    c = text[i]
    c2 = text[i:i+2]
    
    if in_line:
        if c == '\n': in_line = False
        i += 1
        continue
    if in_block:
        if c2 == '*/':
            in_block = False
            i += 2
            continue
        i += 1
        continue
    if in_str:
        if esc:
            esc = False
        elif c == '\\':
            esc = True
        elif c == in_str:
            in_str = None
        i += 1
        continue
        
    if c2 == '//':
        in_line = True
        i += 2
        continue
    if c2 == '/*':
        in_block = True
        i += 2
        continue
    if c in ('"', "'", "`"):
        in_str = c
        i += 1
        continue
        
    if c in ('{', '(', '['):
        stack.append((c, i))
    elif c in ('}', ')', ']'):
        if stack:
            op, pos = stack.pop()
            exp = {'}': '{', ')': '(', ']': '['}[c]
            if op != exp:
                ln_op = text[:pos].count('\n') + 1
                ln_cl = text[:i].count('\n') + 1
                print(f"Mismatched pair: '{op}' at line {ln_op} closed by '{c}' at line {ln_cl}")
                break
        else:
            ln = text[:i].count('\n') + 1
            print(f"Excess closing '{c}' at line {ln}")
    i += 1

print(f"Remaining on stack: {len(stack)}")
for op, pos in stack:
    ln = text[:pos].count('\n') + 1
    snippet = text[pos:pos+40].replace('\n', ' ')
    print(f"  Unclosed '{op}' at line {ln}: {snippet}")
