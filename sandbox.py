"""Execute candidate code against a list of tests in a separate subprocess.

NOTE: this is process isolation with timeouts, NOT a security sandbox. The
generated code runs with your user's full permissions (filesystem, network,
environment). It is meant for benchmark code from the configured LLM; do not
use it to run untrusted code. Use a container/VM for real isolation.

Each test is a snippet of Python (usually one `assert`). Tests run one by one so
we get a per-test pass/fail plus a useful error message (including the actual
value returned for `assert f(x) == y` style tests) to feed back to the Debugger.
"""
import json
import os
import subprocess
import sys
import tempfile

PER_TEST_TIMEOUT = 3      # seconds (Unix only; uses SIGALRM)
TOTAL_TIMEOUT = 30        # seconds for the whole subprocess

_HARNESS = r'''
import ast, json, sys, signal, io, contextlib
data = json.load(open(sys.argv[1], encoding="utf-8"))
code, tests, per_t = data["code"], data["tests"], data["per_test_timeout"]
HAS_ALARM = hasattr(signal, "SIGALRM")
class TO(Exception): pass
def _h(*a): raise TO()
if HAS_ALARM: signal.signal(signal.SIGALRM, _h)
g = {"__name__": "solution"}
load_err = None
try:
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(code, "<solution>", "exec"), g)
except BaseException as e:
    load_err = f"{type(e).__name__}: {e}"

def actual_value(test):
    """For `assert LEFT == RIGHT` return repr(LEFT) to help debugging."""
    try:
        node = ast.parse(test).body[0]
        if isinstance(node, ast.Assert) and isinstance(node.test, ast.Compare):
            left = ast.unparse(node.test.left)
            return repr(eval(left, dict(g)))
    except BaseException:
        pass
    return None

res = []
for t in tests:
    if load_err:
        res.append({"test": t, "ok": False, "error": "code failed to load: " + load_err}); continue
    try:
        if HAS_ALARM: signal.alarm(per_t)
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(t, "<test>", "exec"), dict(g))
        if HAS_ALARM: signal.alarm(0)
        res.append({"test": t, "ok": True, "error": None})
    except TO:
        res.append({"test": t, "ok": False, "error": f"Timeout (> {per_t}s) - possible infinite loop"})
    except AssertionError as e:
        if HAS_ALARM: signal.alarm(0)
        av = actual_value(t)
        msg = "AssertionError" + (f": {e}" if str(e) else "")
        if av is not None: msg += f" (actual value: {av})"
        res.append({"test": t, "ok": False, "error": msg})
    except BaseException as e:
        if HAS_ALARM: signal.alarm(0)
        res.append({"test": t, "ok": False, "error": f"{type(e).__name__}: {e}"})
print("@@RESULTS@@" + json.dumps(res))
'''


def run_tests(code: str, tests: list[str]) -> list[dict]:
    """Return a list of {"test", "ok", "error"} dicts, one per test."""
    if not tests:
        return []
    with tempfile.TemporaryDirectory() as td:
        hp = os.path.join(td, "harness.py")
        dp = os.path.join(td, "data.json")
        with open(hp, "w", encoding="utf-8") as f:
            f.write(_HARNESS)
        with open(dp, "w", encoding="utf-8") as f:
            json.dump({"code": code, "tests": tests,
                       "per_test_timeout": PER_TEST_TIMEOUT}, f)
        try:
            p = subprocess.run([sys.executable, "-I", hp, dp], cwd=td,
                               capture_output=True, text=True,
                               timeout=TOTAL_TIMEOUT)
            out = p.stdout
        except subprocess.TimeoutExpired:
            return [{"test": t, "ok": False, "error": "Timeout - whole run exceeded limit"}
                    for t in tests]
    marker = out.rfind("@@RESULTS@@")
    if marker == -1:
        err = (p.stderr or "no output").strip().splitlines()[-1:] or ["crash"]
        return [{"test": t, "ok": False, "error": "Crash: " + err[0]} for t in tests]
    return json.loads(out[marker + len("@@RESULTS@@"):])


def is_valid_test(t: str) -> bool:
    try:
        compile(t, "<test>", "exec")
        return True
    except SyntaxError:
        return False
