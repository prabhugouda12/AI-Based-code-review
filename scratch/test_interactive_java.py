"""
scratch/test_interactive_java.py
Test interactive Java execution with Popen stdin.
"""
import subprocess
import threading
import time
import os
import shutil
import tempfile

temp_dir = tempfile.mkdtemp(prefix="java_test_")
try:
    code = """
import java.util.Scanner;
public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        System.out.println("Enter name: ");
        String name = sc.nextLine();
        System.out.println("Enter number: ");
        int num = sc.nextInt();
        System.out.println("Output: " + name + " -> " + (num * 2));
    }
}
"""
    java_file = os.path.join(temp_dir, "Main.java")
    with open(java_file, "w") as f:
        f.write(code)

    # Compile
    comp = subprocess.run(["javac", "Main.java"], cwd=temp_dir, capture_output=True, text=True)
    if comp.returncode != 0:
        print(f"Compilation failed: {comp.stderr}")
    else:
        print("Compilation succeeded, running Java...")
        proc = subprocess.Popen(
            ["java", "Main"],
            cwd=temp_dir,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=0
        )
        output_received = []

        def reader():
            while True:
                chunk = proc.stdout.read(1)
                if not chunk:
                    break
                text = chunk.decode("utf-8", errors="replace")
                output_received.append(text)

        t = threading.Thread(target=reader, daemon=True)
        t.start()

        time.sleep(0.5)
        proc.stdin.write(b"Prabhu\n")
        proc.stdin.flush()

        time.sleep(0.5)
        proc.stdin.write(b"25\n")
        proc.stdin.flush()

        proc.wait(timeout=5)
        t.join(timeout=2)

        out = "".join(output_received)
        print("Java output:\n", out)
        assert "Output: Prabhu -> 50" in out
        print("✅ Interactive Java Popen test passed!")
finally:
    shutil.rmtree(temp_dir, ignore_errors=True)
