import sys
sys.path.insert(0, r"c:\ai code review")
import subprocess, tempfile, os, re
from app.services.compiler_finder import resolve_binary

code = """
public class Solution {
    public static void main(String[] args) {
        System.out.println("Java Success!");
    }
}
"""

m = re.search(r"public\s+class\s+([A-Za-z0-9_]+)", code)
class_name = m.group(1) if m else "Main"
print("Detected class_name:", class_name)

d = tempfile.mkdtemp()
src_file = os.path.join(d, f"{class_name}.java")
with open(src_file, "w") as fp:
    fp.write(code)

javac_bin = resolve_binary("javac")
java_bin = resolve_binary("java")
print("javac_bin:", javac_bin)
print("java_bin:", java_bin)

env = os.environ.copy()
if javac_bin:
    env["PATH"] = os.path.dirname(javac_bin) + os.pathsep + env.get("PATH", "")

cp = subprocess.run([javac_bin, f"{class_name}.java"], cwd=d, capture_output=True, text=True, env=env)
print("javac returncode:", cp.returncode)
print("javac stdout:", cp.stdout)
print("javac stderr:", cp.stderr)

if cp.returncode == 0:
    rp = subprocess.run([java_bin, class_name], cwd=d, capture_output=True, text=True, env=env)
    print("java returncode:", rp.returncode)
    print("java stdout:", rp.stdout)
    print("java stderr:", rp.stderr)
