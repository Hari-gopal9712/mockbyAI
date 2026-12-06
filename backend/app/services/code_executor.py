import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

RUNNER_PATH = Path(__file__).resolve().parent.parent / "sandbox" / "runner.py"
TIMEOUT_SECONDS = 2.5
MAX_OUTPUT_CHARS = 4000


def _scrubbed_env() -> Dict[str, str]:
    """Pass only minimal PATH/SystemRoot without any API keys or DB credentials."""
    env: Dict[str, str] = {}
    for key in ("PATH", "SystemRoot", "WINDIR", "TEMP", "TMP"):
        if key in os.environ:
            env[key] = os.environ[key]
    return env


def execute_code_in_sandbox(
    language: str,
    code: str,
    test_cases: List[Dict[str, str]],
) -> Dict[str, Any]:
    """Execute candidate code in an isolated subprocess per test case with strict limits."""
    lang = language.lower().strip()
    if lang == "python":
        return _run_python_cases(code, test_cases)
    if lang == "java":
        return _run_java_cases(code, test_cases)
    return {
        "language": lang,
        "compiled": False,
        "compile_error": f"Unsupported language '{language}'.",
        "runtime_error": None,
        "timed_out": False,
        "passed_count": 0,
        "total_count": len(test_cases),
        "results": [],
    }


def _run_python_cases(code: str, test_cases: List[Dict[str, str]]) -> Dict[str, Any]:
    # Syntax-check first
    try:
        compile(code, "<candidate>", "exec")
    except SyntaxError as exc:
        return {
            "language": "python",
            "compiled": False,
            "compile_error": f"SyntaxError on line {exc.lineno}: {exc.msg}",
            "runtime_error": None,
            "timed_out": False,
            "passed_count": 0,
            "total_count": len(test_cases),
            "results": [],
        }

    results = []
    passed_count = 0
    any_timeout = False

    with tempfile.TemporaryDirectory() as sandbox_dir:
        for idx, tc in enumerate(test_cases):
            tc_input = tc.get("input", "")
            expected = tc.get("expected_output", "").strip()
            payload = json.dumps({"code": code, "input": tc_input})

            try:
                proc = subprocess.run(
                    [sys.executable, "-I", str(RUNNER_PATH)],
                    input=payload,
                    capture_output=True,
                    text=True,
                    timeout=TIMEOUT_SECONDS,
                    cwd=sandbox_dir,
                    env=_scrubbed_env(),
                )
            except subprocess.TimeoutExpired:
                any_timeout = True
                results.append(
                    {
                        "test_case_index": idx + 1,
                        "passed": False,
                        "input": tc_input,
                        "expected_output": expected,
                        "actual_output": "",
                        "error": f"Execution timed out after {TIMEOUT_SECONDS}s.",
                    }
                )
                continue

            if proc.returncode != 0 or not proc.stdout.strip():
                results.append(
                    {
                        "test_case_index": idx + 1,
                        "passed": False,
                        "input": tc_input,
                        "expected_output": expected,
                        "actual_output": "",
                        "error": (proc.stderr or "Execution failed.")[:500],
                    }
                )
                continue

            try:
                parsed = json.loads(proc.stdout)
            except json.JSONDecodeError:
                parsed = {"ok": False, "stdout": proc.stdout, "error": "Malformed sandbox output."}

            actual = (parsed.get("stdout") or "").strip()[:MAX_OUTPUT_CHARS]
            err = parsed.get("error")
            passed = bool(parsed.get("ok")) and (actual == expected)
            if passed:
                passed_count += 1
            results.append(
                {
                    "test_case_index": idx + 1,
                    "passed": passed,
                    "input": tc_input,
                    "expected_output": expected,
                    "actual_output": actual,
                    "error": err,
                }
            )

    return {
        "language": "python",
        "compiled": True,
        "compile_error": None,
        "runtime_error": None,
        "timed_out": any_timeout,
        "passed_count": passed_count,
        "total_count": len(test_cases),
        "results": results,
    }


def _run_java_cases(code: str, test_cases: List[Dict[str, str]]) -> Dict[str, Any]:
    javac_bin = shutil.which("javac")
    java_bin = shutil.which("java")
    if not javac_bin or not java_bin:
        return {
            "language": "java",
            "compiled": False,
            "compile_error": "Java JDK (javac/java) is not installed on this host. Switch to Python or install JDK 17+.",
            "runtime_error": None,
            "timed_out": False,
            "passed_count": 0,
            "total_count": len(test_cases),
            "results": [],
        }

    with tempfile.TemporaryDirectory() as sandbox_dir:
        src_path = Path(sandbox_dir) / "Main.java"
        src_path.write_text(code, encoding="utf-8")

        try:
            comp = subprocess.run(
                [javac_bin, "-J-Xmx128m", str(src_path)],
                capture_output=True,
                text=True,
                timeout=8.0,
                cwd=sandbox_dir,
                env=_scrubbed_env(),
            )
        except subprocess.TimeoutExpired:
            return {
                "language": "java",
                "compiled": False,
                "compile_error": "Java compilation timed out.",
                "runtime_error": None,
                "timed_out": True,
                "passed_count": 0,
                "total_count": len(test_cases),
                "results": [],
            }

        if comp.returncode != 0:
            return {
                "language": "java",
                "compiled": False,
                "compile_error": (comp.stderr or comp.stdout)[:1000],
                "runtime_error": None,
                "timed_out": False,
                "passed_count": 0,
                "total_count": len(test_cases),
                "results": [],
            }

        results = []
        passed_count = 0
        any_timeout = False
        for idx, tc in enumerate(test_cases):
            tc_input = tc.get("input", "")
            expected = tc.get("expected_output", "").strip()
            try:
                run = subprocess.run(
                    [java_bin, "-Xmx128m", "-cp", sandbox_dir, "Main"],
                    input=tc_input,
                    capture_output=True,
                    text=True,
                    timeout=TIMEOUT_SECONDS,
                    cwd=sandbox_dir,
                    env=_scrubbed_env(),
                )
                actual = (run.stdout or "").strip()[:MAX_OUTPUT_CHARS]
                err = (run.stderr or "").strip()[:500] or None
                passed = run.returncode == 0 and actual == expected
                if passed:
                    passed_count += 1
                results.append(
                    {
                        "test_case_index": idx + 1,
                        "passed": passed,
                        "input": tc_input,
                        "expected_output": expected,
                        "actual_output": actual,
                        "error": err,
                    }
                )
            except subprocess.TimeoutExpired:
                any_timeout = True
                results.append(
                    {
                        "test_case_index": idx + 1,
                        "passed": False,
                        "input": tc_input,
                        "expected_output": expected,
                        "actual_output": "",
                        "error": f"Execution timed out after {TIMEOUT_SECONDS}s.",
                    }
                )

        return {
            "language": "java",
            "compiled": True,
            "compile_error": None,
            "runtime_error": None,
            "timed_out": any_timeout,
            "passed_count": passed_count,
            "total_count": len(test_cases),
            "results": results,
        }
