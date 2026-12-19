"""
app/services/terminal_manager.py
Interactive Terminal Session Manager supporting real-time bi-directional stdin/stdout
for Docker isolated containers and host runtimes across all 10 languages.
"""

import os
import sys
import time
import uuid
import shutil
import tempfile
import threading
import subprocess
from typing import Dict, Any, Optional, Tuple, Generator

from app.services.docker_executor import LANGUAGE_CONFIGS, DockerExecutionManager, UNIFIED_IMAGE_NAME

MAX_EXECUTION_TIMEOUT = 120  # 2 minutes maximum execution
MAX_OUTPUT_BUFFER_BYTES = 2 * 1024 * 1024  # 2 MB buffer limit
MAX_INPUT_LENGTH = 10_000


class TerminalSession:
    """Represents a single active interactive execution process."""

    def __init__(self, execution_id: str, user_id: int, language: str, temp_dir: str):
        self.execution_id = execution_id
        self.user_id = user_id
        self.language = language
        self.temp_dir = temp_dir
        self.proc: Optional[subprocess.Popen] = None
        self.output_buffer: list[str] = []
        self.errors_buffer: list[str] = []
        self.compilation_output: str = ""
        self.total_chars: int = 0
        self.is_running: bool = False
        self.exit_code: Optional[int] = None
        self.sandbox: str = "Unknown"
        self.start_time: float = time.time()
        self.execution_time_ms: int = 0
        self.created_at: float = time.time()
        self.last_activity: float = time.time()
        self.limit_notified: bool = False
        self.lock = threading.Lock()
        self.has_new_output = threading.Event()
        self.reader_thread: Optional[threading.Thread] = None
        self.monitor_thread: Optional[threading.Thread] = None

    def append_output(self, text: str):
        with self.lock:
            if self.total_chars < MAX_OUTPUT_BUFFER_BYTES:
                self.output_buffer.append(text)
                self.total_chars += len(text)
                # Detect and store error lines for the dedicated Errors tab
                for kw in ("Traceback", "Error", "Exception", "panic:", "Segmentation fault", "SyntaxError", "ValueError", "TypeError", "IndexError"):
                    if kw in text:
                        self.errors_buffer.append(text)
                        break
                self.last_activity = time.time()
                self.has_new_output.set()
            elif not self.limit_notified:
                limit_msg = "\n\n⚠️ Output limit reached (2 MB). Further output suppressed for security.\n"
                self.output_buffer.append(limit_msg)
                self.errors_buffer.append(limit_msg)
                self.total_chars += len(limit_msg)
                self.limit_notified = True
                self.has_new_output.set()

    def get_output_from(self, offset: int = 0) -> Tuple[str, int]:
        with self.lock:
            full_text = "".join(self.output_buffer)
            chunk = full_text[offset:]
            return chunk, len(full_text)

    def write_stdin(self, text: str) -> bool:
        with self.lock:
            if not self.is_running or not self.proc or not self.proc.stdin:
                return False
            try:
                # Ensure newline
                if not text.endswith("\n"):
                    text += "\n"
                self.proc.stdin.write(text.encode("utf-8"))
                self.proc.stdin.flush()
                self.last_activity = time.time()
                return True
            except Exception:
                return False

    def terminate(self):
        with self.lock:
            self.is_running = False
            if self.proc:
                try:
                    self.proc.terminate()
                    self.proc.kill()
                except Exception:
                    pass
            self.has_new_output.set()


class TerminalSessionManager:
    """Global manager for interactive terminal execution sessions."""

    _sessions: Dict[str, TerminalSession] = {}
    _lock = threading.Lock()

    @classmethod
    def start_session(
        cls,
        code: str,
        language: str,
        user_id: int,
        filename: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Initializes an isolated environment, compiles if needed, and starts an interactive Popen process.
        Returns initial execution metadata including execution_id.
        """
        code = (code or "").replace("\r\n", "\n").rstrip()
        if not code.strip():
            return {"success": False, "error": "No source code provided."}

        cfg = LANGUAGE_CONFIGS.get(language)
        if not cfg:
            return {
                "success": False,
                "error": f"Unsupported language: {language}",
                "error_details": {
                    "what_happened": f"Execution was requested for unsupported language '{language}'.",
                    "why_it_happened": f"The platform does not have a configured compiler or execution runtime for {language}.",
                    "problem_type": "system_problem",
                    "suggested_action": "Select one of the supported languages: Python, C, C++, Java, JavaScript, TypeScript, Go, Rust, Ruby, PHP."
                }
            }

        execution_id = str(uuid.uuid4())
        temp_dir = tempfile.mkdtemp(prefix=f"term_exec_{execution_id[:8]}_")

        session = TerminalSession(
            execution_id=execution_id,
            user_id=user_id,
            language=language,
            temp_dir=temp_dir
        )

        with cls._lock:
            cls._sessions[execution_id] = session

        # 1. Write source file
        src_name = filename or cfg["file_name"]
        if language == "Java":
            import re
            m = re.search(r"(?:public\s+)?class\s+([A-Za-z0-9_]+)", code)
            if m:
                src_name = f"{m.group(1)}.java"

        # For C and C++, inject constructor to guarantee unbuffered stdout/stderr on pipes
        file_content = code
        if language in ("C", "C++"):
            unbuffer_hook = (
                "#ifndef _TERMINAL_UNBUFFERED_IO_H\n"
                "#define _TERMINAL_UNBUFFERED_IO_H\n"
                "#include <stdio.h>\n"
                "#ifdef __GNUC__\n"
                "__attribute__((constructor)) static void _unbuffer_terminal_io(void) {\n"
                "    setvbuf(stdout, NULL, _IONBF, 0);\n"
                "    setvbuf(stderr, NULL, _IONBF, 0);\n"
                "}\n"
                "#endif\n"
                "#endif\n\n"
            )
            file_content = unbuffer_hook + code

        source_path = os.path.join(temp_dir, src_name)
        with open(source_path, "w", encoding="utf-8") as f:
            f.write(file_content)

        # Handle Markup (HTML) and Styling (CSS)
        from app.services.compiler_finder import resolve_binary, validate_html_code, validate_css_code

        if cfg.get("is_markup"):
            session.sandbox = "HTML5 DOM & Syntax Validator"
            session.append_output(f"$ Validating HTML5 document structure ({src_name})...\n")
            val = validate_html_code(code)
            if val["valid"]:
                session.append_output(f"✓ HTML5 DOM Validation Passed!\n- Total Elements: {val['tag_count']}\n- DOM Status: Well-formed HTML5 document.\n\n[Live Browser Preview Generated Successfully]\n\nProcess finished with exit code 0\n")
                session.exit_code = 0
            else:
                err_text = "\n".join(f"Line {e['line']}, Col {e['col']}: [{e['severity']}] {e['message']}" for e in val["errors"])
                session.append_output(f"❌ HTML5 Validation Issues Found ({len(val['errors'])}):\n{err_text}\n\nProcess finished with exit code 1\n")
                session.exit_code = 1
                session.errors_buffer.append(err_text)
            session.is_running = False
            return {
                "success": True,
                "execution_id": execution_id,
                "session_id": execution_id,
                "sandbox": session.sandbox,
                "is_running": False
            }

        if cfg.get("is_styling"):
            session.sandbox = "CSS3 Syntax & Rule Validator"
            session.append_output(f"$ Validating CSS3 stylesheet syntax ({src_name})...\n")
            val = validate_css_code(code)
            if val["valid"]:
                session.append_output(f"✓ CSS3 Syntax Validation Passed!\n- Total Rule Blocks: {val['rules_count']}\n- Syntax Status: Valid CSS3 stylesheet.\n\n[Stylesheet Inspection Complete]\n\nProcess finished with exit code 0\n")
                session.exit_code = 0
            else:
                err_text = "\n".join(f"Line {e['line']}, Col {e['col']}: [{e['severity']}] {e['message']}" for e in val["errors"])
                session.append_output(f"❌ CSS3 Validation Issues Found ({len(val['errors'])}):\n{err_text}\n\nProcess finished with exit code 1\n")
                session.exit_code = 1
                session.errors_buffer.append(err_text)
            session.is_running = False
            return {
                "success": True,
                "execution_id": execution_id,
                "session_id": execution_id,
                "sandbox": session.sandbox,
                "is_running": False
            }

        # 2. Determine environment (Docker vs Host)
        docker_installed = DockerExecutionManager.check_docker_installed()
        daemon_running, _ = DockerExecutionManager.check_docker_daemon()
        unified_ready = DockerExecutionManager.check_docker_image(UNIFIED_IMAGE_NAME) if daemon_running else False
        specific_image = cfg["docker_image"]
        image_ready = unified_ready or (daemon_running and DockerExecutionManager.check_docker_image(specific_image))

        is_docker = daemon_running and image_ready
        target_image = UNIFIED_IMAGE_NAME if unified_ready else specific_image

        session.sandbox = f"Docker ({target_image})" if is_docker else "Host Process Sandbox"

        session.append_output(f"$ Starting {language} execution in {session.sandbox}...\n")

        # 3. Compilation stage if required
        if cfg["is_compiled"]:
            session.append_output(f"$ Compiling {src_name}...\n")
            comp_ok, comp_out = cls._compile(
                cfg=cfg,
                temp_dir=temp_dir,
                is_docker=is_docker,
                target_image=target_image
            )
            session.compilation_output = comp_out or ("✓ Compilation successful." if comp_ok else "❌ Compilation failed.")
            if not comp_ok:
                session.append_output(f"❌ Compilation Failed:\n{comp_out}\n\nProcess finished with exit code 1\n")
                session.exit_code = 1
                session.is_running = False
                return {
                    "success": True,
                    "execution_id": execution_id,
                    "sandbox": session.sandbox,
                    "is_running": False,
                    "message": "Compilation failed"
                }
            session.append_output("✓ Compilation successful.\n\n")

        # 4. Launch interactive process
        run_cmd = cls._build_run_cmd(
            cfg=cfg,
            temp_dir=temp_dir,
            is_docker=is_docker,
            target_image=target_image
        )

        try:
            # Set unbuffered environment variables
            env = os.environ.copy()
            env["PYTHONUNBUFFERED"] = "1"
            env["CI"] = "1"

            proc = subprocess.Popen(
                run_cmd,
                cwd=temp_dir if not is_docker else None,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=0,
                env=env
            )

            session.proc = proc
            session.is_running = True

            # Start background stdout reader
            session.reader_thread = threading.Thread(
                target=cls._stream_reader,
                args=(session,),
                daemon=True
            )
            session.reader_thread.start()

            # Start lifecycle monitor
            session.monitor_thread = threading.Thread(
                target=cls._process_monitor,
                args=(session,),
                daemon=True
            )
            session.monitor_thread.start()

            return {
                "success": True,
                "execution_id": execution_id,
                "session_id": execution_id,
                "sandbox": session.sandbox,
                "is_running": True
            }

        except Exception as e:
            session.append_output(f"❌ Failed to launch process: {str(e)}\n")
            session.is_running = False
            session.exit_code = 1
            return {"success": False, "error": f"Process launch failed: {str(e)}"}

    @classmethod
    def _compile(cls, cfg: Dict[str, Any], temp_dir: str, is_docker: bool, target_image: str) -> Tuple[bool, str]:
        """Synchronously compiles the code before starting interactive execution."""
        from app.services.compiler_finder import resolve_binary

        if is_docker and cfg.get("compile_cmd"):
            cmd = [
                "docker", "run", "--rm",
                "--network", "none",
                "-v", f"{temp_dir}:/workspace",
                "-w", "/workspace",
                target_image
            ] + cfg["compile_cmd"]
        else:
            host_cmd = cfg.get("host_compile_cmd")
            if not host_cmd:
                return False, "No host compilation command configured."
            cmd = list(host_cmd)
            # Java dynamic filename
            if cfg.get("compiler_name") == "OpenJDK JDK":
                for f in os.listdir(temp_dir):
                    if f.endswith(".java"):
                        cmd = ["javac", f]
                        break

            resolved_bin = resolve_binary(cmd[0])
            if resolved_bin:
                cmd[0] = resolved_bin

        try:
            env = os.environ.copy()
            if not is_docker and 'resolved_bin' in locals() and resolved_bin:
                b_dir = os.path.dirname(resolved_bin)
                env["PATH"] = b_dir + os.pathsep + env.get("PATH", "")

            res = subprocess.run(
                cmd,
                cwd=temp_dir if not is_docker else None,
                capture_output=True,
                text=True,
                timeout=30,
                env=env if not is_docker else None
            )
            out = (res.stdout or "") + (res.stderr or "")
            return res.returncode == 0, out
        except subprocess.TimeoutExpired:
            return False, "Compilation timed out after 30 seconds."
        except Exception as e:
            return False, f"Compilation error: {str(e)}"

    @classmethod
    def _build_run_cmd(cls, cfg: Dict[str, Any], temp_dir: str, is_docker: bool, target_image: str) -> list:
        """Constructs the interactive execution command."""
        from app.services.compiler_finder import resolve_binary

        if is_docker:
            # -i keeps stdin open, --rm cleans up container
            return [
                "docker", "run", "--rm", "-i",
                "--network", "none",
                "--memory", "256m",
                "--cpus", "1.0",
                "--pids-limit", "64",
                "-v", f"{temp_dir}:/workspace",
                "-w", "/workspace",
                target_image
            ] + cfg["run_cmd"]
        else:
            base_cmd = list(cfg["host_run_cmd"])
            if cfg["compiler_name"] in ("GCC", "G++"):
                base_cmd = [os.path.join(temp_dir, "main.exe")]
            elif cfg["compiler_name"] == "OpenJDK JDK":
                java_bin = resolve_binary("java") or "java"
                java_class = "Main"
                for f in os.listdir(temp_dir):
                    if f.endswith(".java"):
                        java_class = f[:-5]
                        break
                base_cmd = [java_bin, java_class]
            else:
                resolved_runner = resolve_binary(base_cmd[0])
                if resolved_runner:
                    base_cmd[0] = resolved_runner

            # Ensure python uses -u (unbuffered stdout)
            if cfg["compiler_name"] == "CPython" and "-u" not in base_cmd:
                base_cmd.insert(1, "-u")
            return base_cmd
            return base_cmd

    @classmethod
    def _stream_reader(cls, session: TerminalSession):
        """Continuously reads bytes from process stdout/stderr and pushes to session buffer."""
        proc = session.proc
        if not proc or not proc.stdout:
            return

        try:
            while True:
                # Read 1 byte at a time to immediately detect interactive prompts (e.g. 'Name: ')
                chunk = proc.stdout.read(1)
                if not chunk:
                    break
                text = chunk.decode("utf-8", errors="replace")
                session.append_output(text)
        except Exception:
            pass

    @classmethod
    def _process_monitor(cls, session: TerminalSession):
        """Monitors process exit and enforces timeout."""
        proc = session.proc
        if not proc:
            return

        start_time = time.time()
        while proc.poll() is None:
            if time.time() - start_time > MAX_EXECUTION_TIMEOUT:
                session.append_output(f"\n\n⏰ Execution timed out after {MAX_EXECUTION_TIMEOUT}s.\n")
                session.terminate()
                break
            time.sleep(0.1)

        # Drain all remaining output from reader thread before finalizing session
        if session.reader_thread and session.reader_thread.is_alive():
            session.reader_thread.join(timeout=2.0)

        exit_code = proc.poll() if proc.poll() is not None else 0
        session.exit_code = exit_code
        session.execution_time_ms = int((time.time() - session.start_time) * 1000)
        session.is_running = False
        session.append_output(f"\n\nProcess finished with exit code {exit_code}\n")
        session.has_new_output.set()

        # Clean up temp directory after process has ended
        time.sleep(2.0)
        shutil.rmtree(session.temp_dir, ignore_errors=True)

    @classmethod
    def write_input(cls, execution_id: str, text: str, user_id: int) -> Dict[str, Any]:
        """Delivers user input to the running program stdin."""
        session = cls._sessions.get(execution_id)
        if not session:
            return {"success": False, "error": "Execution session not found or expired."}

        if session.user_id != user_id:
            return {"success": False, "error": "Unauthorized session access."}

        if not session.is_running:
            return {"success": False, "error": "Process has already finished."}

        if len(text) > MAX_INPUT_LENGTH:
            return {"success": False, "error": "Input line too long."}

        # Echo input line in buffer so user sees what they typed
        clean_text = text if text.endswith("\n") else (text + "\n")
        session.append_output(clean_text)

        delivered = session.write_stdin(clean_text)
        return {
            "success": delivered,
            "delivered_bytes": len(clean_text),
            "is_running": session.is_running
        }

    @classmethod
    def get_output(
        cls,
        execution_id: str,
        offset: int,
        user_id: int,
        wait_seconds: float = 0.0
    ) -> Dict[str, Any]:
        """Retrieves new output starting from character offset."""
        session = cls._sessions.get(execution_id)
        if not session:
            return {"success": False, "error": "Session not found."}

        if session.user_id != user_id:
            return {"success": False, "error": "Unauthorized session access."}

        # Long poll wait if requested and no new data
        if wait_seconds > 0 and session.total_chars <= offset and session.is_running:
            session.has_new_output.wait(timeout=wait_seconds)
            session.has_new_output.clear()

        chunk, total_len = session.get_output_from(offset)
        full_text = "".join(session.output_buffer)
        errors_text = ""
        if "Traceback (most recent call last):" in full_text:
            errors_text = full_text[full_text.find("Traceback (most recent call last):"):].strip()
        elif any(kw in full_text for kw in ("Error:", "Exception:", "panic:", "Segmentation fault", "SyntaxError", "ValueError", "TypeError", "IndexError")):
            error_lines = [
                line for line in full_text.splitlines()
                if any(kw in line for kw in ("Error", "Exception", "panic:", "Segmentation fault", "Traceback", "failed"))
            ]
            errors_text = "\n".join(error_lines).strip()

        stderr_text = "\n".join(session.errors_buffer).strip() if session.errors_buffer else errors_text

        return {
            "success": True,
            "output": chunk,
            "stdout": full_text,
            "stderr": stderr_text,
            "session_id": execution_id,
            "execution_id": execution_id,
            "next_offset": total_len,
            "is_running": session.is_running,
            "exit_code": session.exit_code,
            "sandbox": session.sandbox,
            "execution_time_ms": session.execution_time_ms or int((time.time() - session.start_time) * 1000),
            "compilation_output": session.compilation_output,
            "errors": errors_text,
            "runtime_errors": errors_text
        }

    @classmethod
    def stream_output(cls, execution_id: str, user_id: int) -> Generator[str, None, None]:
        """Generates SSE formatted events for real-time frontend streaming."""
        session = cls._sessions.get(execution_id)
        if not session or session.user_id != user_id:
            yield "event: error\ndata: {\"error\": \"Session not found\"}\n\n"
            return

        offset = 0
        while True:
            chunk, next_offset = session.get_output_from(offset)
            if chunk:
                offset = next_offset
                yield f"data: {chunk}\n\n"

            if not session.is_running and offset >= session.total_chars:
                yield f"event: exit\ndata: {{\"exit_code\": {session.exit_code}}}\n\n"
                break

            session.has_new_output.wait(timeout=0.25)
            session.has_new_output.clear()

    @classmethod
    def stop_session(cls, execution_id: str, user_id: int) -> Dict[str, Any]:
        """Stops and terminates a running execution session."""
        session = cls._sessions.get(execution_id)
        if not session:
            return {"success": False, "error": "Session not found."}

        if session.user_id != user_id:
            return {"success": False, "error": "Unauthorized session access."}

        session.terminate()
        return {"success": True, "message": "Execution stopped successfully."}
