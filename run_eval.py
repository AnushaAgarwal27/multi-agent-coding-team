"""Run every system on every benchmark problem and score with hidden tests.

    python run_eval.py                       # default systems: single, self_refine, mas
    python run_eval.py --systems all         # also run the no-planner ablation
    python run_eval.py --mock                # offline pipeline check (meaningless numbers)

Results are saved after EVERY problem to results/results.json, so if you hit a
rate limit or close the laptop, just run the same command again - it resumes.
"""
import argparse
import json
import os
import time

from agents import SYSTEMS, LABELS, Trace
from llm import LLM, MockLLM
from problems import PROBLEMS
from sandbox import run_tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", default="single,self_refine,mas",
                    help="comma list or 'all' (" + ",".join(SYSTEMS) + ")")
    ap.add_argument("--problems", default="all", help="e.g. P01,P05 or all")
    ap.add_argument("--out", default=None)
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()

    systems = list(SYSTEMS) if a.systems == "all" else a.systems.split(",")
    probs = PROBLEMS if a.problems == "all" else [p for p in PROBLEMS if p["id"] in a.problems.split(",")]
    out_dir = a.out or ("results_mock" if a.mock else "results")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "results.json")

    llm = MockLLM() if a.mock else LLM()
    if not a.mock and not llm.api_key:
        raise SystemExit("LLM_API_KEY is not set. See README.md.")

    db = json.load(open(path)) if os.path.exists(path) else {"meta": {}, "runs": []}
    if db["meta"].get("model") not in (None, llm.model):
        raise SystemExit(f"{path} has results for model {db['meta']['model']} but you are "
                         f"running {llm.model}. Use --out to pick a new folder.")
    db["meta"].update({"model": llm.model, "base_url": llm.base_url,
                       "mock": a.mock, "temperature": llm.temperature})
    done = {(r["system"], r["problem"]) for r in db["runs"]}

    print(f"Model: {llm.model}   systems: {systems}   problems: {len(probs)}\n")
    break_all = False
    for sysname in systems:
        if break_all:
            break
        for p in probs:
            if (sysname, p["id"]) in done:
                continue
            before = llm.stats()
            t0 = time.time()
            err = None
            try:
                code, trace, info = SYSTEMS[sysname](llm, p, Trace())
            except Exception as e:
                # Never record an API failure as a wrong answer: stop, keep what
                # is saved, and let the user re-run the same command to resume.
                print(f"\n!! Stopped on {sysname} {p['id']}: {str(e)[:400]}")
                print(f"Progress is saved in {path}. Re-run the same command to resume"
                      " (after the limit resets if it was a daily limit).")
                break_all = True
                break
            secs = time.time() - t0
            after = llm.stats()
            hidden = run_tests(code, p["hidden_tests"]) if code else []
            n_ok = sum(r["ok"] for r in hidden)
            passed = bool(hidden) and n_ok == len(hidden)
            rec = {"system": sysname, "problem": p["id"], "passed": passed,
                   "hidden_passed": n_ok, "hidden_total": len(p["hidden_tests"]),
                   "llm_calls": after["calls"] - before["calls"],
                   "prompt_tokens": after["prompt_tokens"] - before["prompt_tokens"],
                   "completion_tokens": after["completion_tokens"] - before["completion_tokens"],
                   "seconds": round(secs, 2), "info": info, "error": err,
                   "final_code": code, "trace": trace.events,
                   "hidden_failures": [r for r in hidden if not r["ok"]]}
            db["runs"].append(rec)
            json.dump(db, open(path, "w"), indent=1)
            print(f"{LABELS[sysname]:28s} {p['id']} {p['entry_point']:26s} "
                  f"{'PASS' if passed else 'fail'}  ({n_ok}/{len(p['hidden_tests'])} hidden, "
                  f"{rec['llm_calls']} calls, {secs:.1f}s){'  ERROR: ' + err if err else ''}")

    # summary
    print("\n=== SUMMARY ===")
    print(f"{'System':30s} {'pass@1':>8s} {'hidden%':>8s} {'calls/prob':>11s} {'tokens/prob':>12s}")
    for s in systems:
        rs = [r for r in db["runs"] if r["system"] == s]
        if not rs:
            continue
        n = len(rs)
        print(f"{LABELS[s]:30s} {sum(r['passed'] for r in rs)}/{n:<6d}"
              f"{100*sum(r['hidden_passed'] for r in rs)/sum(r['hidden_total'] for r in rs):7.1f}% "
              f"{sum(r['llm_calls'] for r in rs)/n:11.1f} "
              f"{sum(r['prompt_tokens']+r['completion_tokens'] for r in rs)/n:12.0f}")
    print(f"\nSaved to {path}")


if __name__ == "__main__":
    main()
