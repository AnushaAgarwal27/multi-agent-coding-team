"""Live demo: watch the agents collaborate on one problem.

    python demo.py                 # default problem P15 (CSV line splitting)
    python demo.py P13             # pick a problem
    python demo.py P13 --compare   # also show what a single agent produces
    python demo.py --list          # list problems
    python demo.py --mock          # offline (scripted) run, no API key needed
"""
import os
import sys
import textwrap

os.system("")  # enables ANSI colours on Windows terminals

COLORS = {"Planner": "\033[95m", "Coder": "\033[94m", "Tester": "\033[93m",
          "Executor": "\033[90m", "Debugger": "\033[91m", "Arbiter": "\033[96m",
          "SingleAgent": "\033[97m"}
RESET, BOLD = "\033[0m", "\033[1m"


def show(agent, content):
    c = next((v for k, v in COLORS.items() if agent.startswith(k)), "")
    print(f"\n{c}{BOLD}┌─ {agent} " + "─" * max(0, 60 - len(agent)) + RESET)
    lines = content.strip().splitlines()
    if len(lines) > 30:
        lines = lines[:30] + [f"... ({len(lines) - 30} more lines)"]
    for ln in lines:
        print(f"{c}│{RESET} {ln}")


def main():
    from agents import run_mas, run_single, Trace
    from llm import LLM, MockLLM
    from problems import PROBLEMS, BY_ID
    from sandbox import run_tests

    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    if "--list" in sys.argv:
        for p in PROBLEMS:
            print(p["id"], p["entry_point"])
        return
    p = BY_ID[args[0].upper()] if args else BY_ID["P15"]
    llm = MockLLM() if "--mock" in sys.argv else LLM()
    if not llm.api_key:
        raise SystemExit("Set LLM_API_KEY first (see README.md)")

    print(f"{BOLD}=== Multi-agent coding team  |  model: {llm.model}  |  problem {p['id']} ==={RESET}")
    print(textwrap.indent(p["prompt"], "  "))

    code, trace, info = run_mas(llm, p, Trace(live=True))
    hidden = run_tests(code, p["hidden_tests"])
    ok = sum(r["ok"] for r in hidden)
    verdict = "PASS" if ok == len(hidden) else "FAIL"
    print(f"\n{BOLD}=== Multi-agent result on HIDDEN tests: {ok}/{len(hidden)}  -> {verdict} ==={RESET}")
    print(f"LLM calls: {llm.calls}   debug rounds: {info['rounds']}   "
          f"tests disputed: {info['disputes']}   tests dropped by Arbiter: {info['tests_dropped']}")
    for r in hidden:
        if not r["ok"]:
            print("  failed:", r["test"].splitlines()[0], "->", r["error"])

    if "--compare" in sys.argv:
        print(f"\n{BOLD}=== Baseline: single agent, same model ==={RESET}")
        code1, _ = run_single(llm, p, Trace(live=True))
        h1 = run_tests(code1, p["hidden_tests"])
        ok1 = sum(r["ok"] for r in h1)
        print(f"\n{BOLD}=== Single-agent result on HIDDEN tests: {ok1}/{len(h1)} ==={RESET}")
        for r in h1:
            if not r["ok"]:
                print("  failed:", r["test"].splitlines()[0], "->", r["error"])


if __name__ == "__main__":
    main()
