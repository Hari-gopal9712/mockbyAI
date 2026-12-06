"""Isolated code execution helper invoked in a fresh, scrubbed subprocess.

Never imported or executed directly inside the FastAPI server process.
"""
import builtins
import io
import json
import sys
from contextlib import redirect_stdout

BLOCKED_MODULES = {
    "os", "subprocess", "socket", "http", "urllib", "requests", "httpx",
    "shutil", "pathlib", "ctypes", "multiprocessing", "threading", "webbrowser",
    "ftplib", "smtplib", "ssl", "importlib",
}


def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    root_mod = name.split(".")[0]
    if root_mod in BLOCKED_MODULES:
        raise ImportError(f"Module '{root_mod}' is disabled in the interview sandbox.")
    return __import__(name, globals, locals, fromlist, level)


def _restricted_open(*_args, **_kwargs):
    raise PermissionError("Filesystem writes/reads outside stdin/stdout are disabled in the sandbox.")


def run_python_code(code: str, stdin_data: str) -> dict:
    safe_builtins = {
        k: getattr(builtins, k)
        for k in dir(builtins)
        if k not in {"open", "eval", "exec", "compile", "__import__", "input"}
    }
    safe_builtins["__import__"] = _safe_import
    safe_builtins["open"] = _restricted_open

    stdout_buf = io.StringIO()
    stdin_buf = io.StringIO(stdin_data)

    def _safe_input(prompt=""):
        line = stdin_buf.readline()
        if line == "":
            raise EOFError("EOF when reading a line")
        return line.rstrip("\r\n")

    safe_builtins["input"] = _safe_input

    orig_stdin = sys.stdin
    sys.stdin = stdin_buf
    namespace = {"__builtins__": safe_builtins, "__name__": "__main__"}
    try:
        with redirect_stdout(stdout_buf):
            exec(compile(code, "<candidate_solution>", "exec"), namespace, namespace)  # noqa: S102
        return {"ok": True, "stdout": stdout_buf.getvalue(), "error": None}
    except Exception as exc:
        return {"ok": False, "stdout": stdout_buf.getvalue(), "error": f"{type(exc).__name__}: {exc}"}
    finally:
        sys.stdin = orig_stdin


if __name__ == "__main__":
    payload = json.loads(sys.stdin.read())
    result = run_python_code(payload["code"], payload.get("input", ""))
    sys.stdout.write(json.dumps(result))
