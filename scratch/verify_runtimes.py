import subprocess, os, sys

# Python
res_py = subprocess.run([sys.executable, "-c", "print('Python OK:', 21 * 2)"], capture_output=True, text=True)
print(res_py.stdout.strip())

# Java
res_java = subprocess.run(["java", "-version"], capture_output=True, text=True)
print("Java OK:", (res_java.stderr or res_java.stdout).splitlines()[0])

# C / C++
gcc_path = r"C:\Program Files\CodeBlocks\MinGW\bin\gcc.exe"
gpp_path = r"C:\Program Files\CodeBlocks\MinGW\bin\g++.exe"
res_gcc = subprocess.run([gcc_path, "--version"], capture_output=True, text=True)
res_gpp = subprocess.run([gpp_path, "--version"], capture_output=True, text=True)
print("GCC OK:", res_gcc.stdout.splitlines()[0])
print("G++ OK:", res_gpp.stdout.splitlines()[0])

# Node.js
node_path = os.path.abspath("tools/nodejs/node.exe")
res_node = subprocess.run([node_path, "-e", "console.log('Node OK:', 10 + 32)"], capture_output=True, text=True)
print(res_node.stdout.strip())
