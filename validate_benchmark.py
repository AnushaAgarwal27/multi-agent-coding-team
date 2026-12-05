"""Sanity check: every reference solution must pass all of its hidden tests,
and a trivial stub must fail them (so the tests actually test something)."""
from problems import PROBLEMS
from sandbox import run_tests

bad = 0
for p in PROBLEMS:
    r = run_tests(p["reference"], p["hidden_tests"])
    ok = sum(x["ok"] for x in r)
    stub = run_tests(f"def {p['entry_point']}(*a, **k):\n    return None", p["hidden_tests"])
    stub_ok = sum(x["ok"] for x in stub)
    flag = "OK " if ok == len(r) and stub_ok < len(r) else "BAD"
    bad += flag == "BAD"
    print(f"{flag} {p['id']} {p['entry_point']:26s} reference {ok}/{len(r)}   stub {stub_ok}/{len(r)}")
    for x in r:
        if not x["ok"]:
            print("     ", x["test"].splitlines()[0], "->", x["error"])
print("\nAll hidden tests validated." if not bad else f"\n{bad} problem(s) need fixing.")
