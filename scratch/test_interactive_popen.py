"""
scratch/test_interactive_popen.py
Test interactive Popen stdin/stdout streaming with Python.
"""
import subprocess
import threading
import time
import sys

# Sample interactive Python script
script_code = """
import sys
name = input("Enter your name: ")
age = input("Enter your age: ")
print(f"Hello {name}, you are {age} years old!")
"""

# Run with python -u (unbuffered)
proc = subprocess.Popen(
    [sys.executable, "-u", "-c", script_code],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    bufsize=0
)

output_received = []

def reader():
    while True:
        # Read 1 byte at a time to catch partial line prompts
        chunk = proc.stdout.read(1)
        if not chunk:
            break
        text = chunk.decode("utf-8", errors="replace")
        output_received.append(text)
        sys.stdout.write(text)
        sys.stdout.flush()

t = threading.Thread(target=reader, daemon=True)
t.start()

# Wait for prompt "Enter your name: "
time.sleep(0.5)

# Write first input
print("[Testing sending name: 'Prabhugouda']")
proc.stdin.write(b"Prabhugouda\n")
proc.stdin.flush()

# Wait for prompt "Enter your age: "
time.sleep(0.5)

# Write second input
print("[Testing sending age: '21']")
proc.stdin.write(b"21\n")
proc.stdin.flush()

proc.wait(timeout=5)
t.join(timeout=2)

full_output = "".join(output_received)
print("\n--- Full Output Captured ---")
print(full_output)
assert "Hello Prabhugouda, you are 21 years old!" in full_output
print("\n✅ Interactive Popen stdin test passed successfully!")
