with open("static/js/main.js", "r", encoding="utf-8") as f:
    lines = f.readlines()

# Track each function
func_name = None
func_start = 0
func_brace_diff = 0

for i, line in enumerate(lines, 1):
    clean = line.split("//")[0]
    # rough string strip
    # replace string contents
    clean_no_str = []
    in_str = None
    esc = False
    for ch in clean:
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == in_str:
                in_str = None
        else:
            if ch in ('"', "'", "`"):
                in_str = ch
            else:
                clean_no_str.append(ch)
    s = "".join(clean_no_str)
    
    if (line.strip().startswith("function ") or "function " in line) and func_name is None:
        func_name = line.strip()[:40]
        func_start = i
        func_brace_diff = 0
        
    for ch in s:
        if ch == "{":
            func_brace_diff += 1
        elif ch == "}":
            func_brace_diff -= 1
            if func_name and func_brace_diff == 0:
                func_name = None

print("At end of file:")
if func_name:
    print(f"Unclosed function starting at line {func_start}: {func_name} (diff: {func_brace_diff})")
else:
    print("All top-level functions closed.")
