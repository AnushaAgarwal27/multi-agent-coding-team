"""The agents and the three systems we compare.

Multi-agent system (MAS):
    Planner  -> analyses the spec, lists edge cases, writes an algorithm plan
    Coder    -> writes the implementation from spec + plan
    Tester   -> independently writes unit tests from the spec ONLY
                (never sees the code, so it does not share the Coder's blind spots)
    Executor -> (tool, not an LLM) runs the Tester's tests on the code
    Debugger -> sees failing tests + errors, fixes the code, and may DISPUTE
                tests it believes contradict the spec
    Arbiter  -> the Planner re-reads the spec and rules KEEP/DROP on each
                disputed test (disagreement resolution)
    Loop Executor -> Debugger (-> Arbiter) for up to MAX_ROUNDS rounds.

Baselines:
    single       one LLM call, zero-shot
    self_refine  one LLM call + one self-review call (same model, no tools)
Ablation:
    mas_no_planner  MAS without the Planner (Coder gets the raw spec)
"""
import re
from sandbox import run_tests, is_valid_test

MAX_ROUNDS = 3

# ----------------------------------------------------------------- prompts
SYS_PLANNER = ("You are the Planner agent in a software team. You analyse "
               "specifications carefully. Be concise.")
SYS_CODER = ("You are the Coder agent in a software team. You write correct, "
             "clean Python 3 code that follows the specification exactly.")
SYS_TESTER = ("You are the Tester agent in a software team. You write unit tests "
              "from a specification, without seeing any implementation.")
SYS_DEBUGGER = ("You are the Debugger agent in a software team. You diagnose "
                "failing tests and fix code. You are skeptical: tests can be "
                "wrong too.")
SYS_SINGLE = "You are an expert Python programmer."

PLAN_TMPL = """Specification:
```python
{spec}
```
Write a short implementation plan:
1. EDGE CASES: list every edge case / special rule stated or implied by the spec.
2. ALGORITHM: numbered steps.
Do NOT write code."""

CODE_TMPL = """Specification:
```python
{spec}
```
{plan_part}Implement the function `{ep}`. Return ONE ```python code block containing
the complete function (plus any imports/helpers it needs). No tests, no prints,
no example usage."""

TEST_TMPL = """Specification:
```python
{spec}
```
Write 8 to 12 unit tests for `{ep}` as Python assert statements.
Rules:
- Exactly one assert per line, each self-contained, calling `{ep}(...)` directly.
- Cover normal cases AND every edge case / error rule in the spec.
- For "raise SomeError" rules write:  assert __raises(SomeError, {ep}, ARG1, ARG2)
  (the helper __raises(exc, fn, *args) is provided; True iff fn(*args) raises exc).
- Only write a test if you are CERTAIN the expected value follows from the spec.
  Work out each expected value step by step in your head first.
Return ONE ```python code block containing only the assert lines."""

DEBUG_TMPL = """Specification:
```python
{spec}
```
{plan_part}Current implementation:
```python
{code}
```
These tests (written by the Tester agent) FAILED:
{failures}

For each failing test decide: is the CODE wrong, or is the TEST wrong (its
expected value contradicts the specification)?
Respond in exactly this format:
DISPUTED: <comma-separated test ids you believe are WRONG, e.g. T2,T5, or "none">
REASON: <one or two sentences>
```python
<the complete corrected implementation (unchanged if the code is right)>
```"""

ARBITER_TMPL = """ARBITER TASK. Specification:
```python
{spec}
```
The Debugger claims these tests are WRONG (contradict the specification):
{disputed}
Debugger's reason: {reason}

Re-read the specification carefully and compute the correct expected value
yourself. For each test answer KEEP (test is correct per spec) or DROP (test
is wrong). Answer one line per test, exactly like:
T2: KEEP
T5: DROP"""

REFINE_TMPL = """Specification:
```python
{spec}
```
Here is a draft implementation:
```python
{code}
```
Review the draft carefully against EVERY rule and edge case in the
specification. Find and fix any bugs. Return ONE ```python code block with the
complete corrected function."""

RAISES_HELPER = '''
def __raises(exc, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except exc:
        return True
    except Exception:
        return False
    return False
'''


# ----------------------------------------------------------------- helpers
def extract_code(text: str) -> str:
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, flags=re.S)
    if blocks:
        return max(blocks, key=len).strip()
    return text.strip()


def extract_tests(text: str, ep: str) -> list[str]:
    body = extract_code(text)
    tests = []
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("assert") and ep in line and is_valid_test(line):
            if line not in tests:
                tests.append(line)
    return tests[:15]


def _fmt_failures(fails):
    return "\n".join(f"{tid}: {r['test']}\n    -> {r['error']}" for tid, r in fails)


class Trace:
    """Records every agent message (for logs, the demo and the report)."""

    def __init__(self, live=False):
        self.events = []
        self.live = live

    def add(self, agent, content):
        self.events.append({"agent": agent, "content": content})
        if self.live:
            from demo import show
            show(agent, content)


# ----------------------------------------------------------------- systems
def run_single(llm, problem, trace=None):
    trace = trace or Trace()
    ep, spec = problem["entry_point"], problem["prompt"]
    out = llm.chat(SYS_SINGLE, CODE_TMPL.format(spec=spec, plan_part="", ep=ep))
    code = extract_code(out)
    trace.add("SingleAgent", code)
    return code, trace


def run_self_refine(llm, problem, trace=None):
    trace = trace or Trace()
    code, trace = run_single(llm, problem, trace)
    out = llm.chat(SYS_SINGLE, REFINE_TMPL.format(spec=problem["prompt"], code=code))
    code = extract_code(out)
    trace.add("SingleAgent (self-review)", code)
    return code, trace


def run_mas(llm, problem, trace=None, use_planner=True, max_rounds=MAX_ROUNDS):
    trace = trace or Trace()
    ep, spec = problem["entry_point"], problem["prompt"]
    info = {"rounds": 0, "tests_written": 0, "tests_dropped": 0,
            "disputes": 0, "internal_pass": False}

    # 1. Planner
    plan = ""
    if use_planner:
        plan = llm.chat(SYS_PLANNER, PLAN_TMPL.format(spec=spec), max_tokens=700)
        trace.add("Planner", plan)
    plan_part = f"Implementation plan from the Planner agent:\n{plan}\n\n" if plan else ""

    # 2. Coder
    code = extract_code(llm.chat(SYS_CODER, CODE_TMPL.format(spec=spec, plan_part=plan_part, ep=ep)))
    trace.add("Coder", code)

    # 3. Tester (independent - sees spec only)
    raw = llm.chat(SYS_TESTER, TEST_TMPL.format(spec=spec, ep=ep), max_tokens=900)
    tests = extract_tests(raw, ep)
    info["tests_written"] = len(tests)
    trace.add("Tester", "\n".join(tests) if tests else "(no valid tests produced)")

    # 4. Execute -> Debug -> Arbitrate loop
    for rnd in range(1, max_rounds + 1):
        if not tests:
            break
        results = run_tests(RAISES_HELPER + "\n" + code, tests)
        fails = [(f"T{i+1}", r) for i, r in enumerate(results) if not r["ok"]]
        trace.add("Executor", f"Round {rnd}: {len(results)-len(fails)}/{len(results)} "
                              f"Tester tests pass" + ("" if not fails else
                              "\n" + _fmt_failures(fails[:6])))
        if not fails:
            info["internal_pass"] = True
            break
        info["rounds"] = rnd
        dbg = llm.chat(SYS_DEBUGGER, DEBUG_TMPL.format(
            spec=spec, plan_part=plan_part, code=code, failures=_fmt_failures(fails[:8])))
        m = re.search(r"DISPUTED:\s*(.*)", dbg)
        disputed = re.findall(r"T\d+", m.group(1)) if m else []
        disputed = [d for d in disputed if d in dict(fails)]
        rm = re.search(r"REASON:\s*(.*)", dbg)
        reason = rm.group(1).strip() if rm else ""
        new_code = extract_code(dbg) if "```" in dbg else code
        trace.add("Debugger", f"DISPUTED: {', '.join(disputed) or 'none'}\nREASON: {reason}\n\n{new_code}")
        code = new_code or code

        # 5. Disagreement resolution: Planner acts as Arbiter
        if disputed:
            info["disputes"] += len(disputed)
            fd = dict(fails)
            verdict = llm.chat(SYS_PLANNER, ARBITER_TMPL.format(
                spec=spec, reason=reason,
                disputed="\n".join(f"{d}: {fd[d]['test']}" for d in disputed)),
                max_tokens=600)
            drop = set(re.findall(r"(T\d+)\s*:\s*DROP", verdict))
            trace.add("Arbiter (Planner)", verdict.strip())
            if drop:
                idx = {f"T{i+1}": t for i, t in enumerate(tests)}
                tests = [t for tid, t in idx.items() if tid not in drop]
                info["tests_dropped"] += len(drop)
    else:
        # loop exhausted: final check so internal_pass is accurate
        if tests:
            results = run_tests(RAISES_HELPER + "\n" + code, tests)
            info["internal_pass"] = all(r["ok"] for r in results)

    return code, trace, info


SYSTEMS = {
    "single": lambda llm, p, tr=None: run_single(llm, p, tr) + ({},),
    "self_refine": lambda llm, p, tr=None: run_self_refine(llm, p, tr) + ({},),
    "mas": lambda llm, p, tr=None: run_mas(llm, p, tr, use_planner=True),
    "mas_no_planner": lambda llm, p, tr=None: run_mas(llm, p, tr, use_planner=False),
}

LABELS = {
    "single": "Single agent",
    "self_refine": "Single agent + self-review",
    "mas": "Multi-agent (full)",
    "mas_no_planner": "Multi-agent w/o Planner",
}
