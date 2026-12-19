import sys
sys.path.insert(0, r"c:\ai code review")
import subprocess, tempfile, os
from app.services.compiler_finder import resolve_binary

d = tempfile.mkdtemp()
f = os.path.join(d, 'main.c')
with open(f, 'w') as fp:
    fp.write('#include <stdio.h>\nint main(void) { printf("hi"); return 0; }\n')

gcc_bin = resolve_binary('gcc')
print("gcc_bin:", gcc_bin)

mingw_dir = os.path.dirname(gcc_bin)
env = os.environ.copy()
env["PATH"] = mingw_dir + os.pathsep + env.get("PATH", "")

p = subprocess.run([gcc_bin, '-O2', '-Wall', 'main.c', '-o', 'main.exe'], cwd=d, capture_output=True, text=True, env=env)
print("returncode:", p.returncode)
print("stdout:", p.stdout)
print("stderr:", p.stderr)

if p.returncode == 0:
    r = subprocess.run([os.path.join(d, 'main.exe')], cwd=d, capture_output=True, text=True, env=env)
    print("exec returncode:", r.returncode)
    print("exec stdout:", r.stdout)
    print("exec stderr:", r.stderr)
