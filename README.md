# Multi-Agent Coding Team

CMPSC 448 final project.

This project tests whether a small team of LLM agents writes better code than a single LLM working alone. The team has four roles: a Planner, a Coder, a Tester and a Debugger. The Planner also settles disagreements about tests. I compare the team against single-agent baselines on 20 Python problems, each scored with hidden unit tests that no agent ever sees.

Everything uses the Python standard library, so there's nothing to install. You need Python 3.9+ and an API key for an OpenAI-compatible endpoint. I used Groq's free tier with `openai/gpt-oss-20b`.

## Setup

Get a key from https://console.groq.com, then set it in your shell:

```bash
export LLM_API_KEY="your-key"
```

On Windows (PowerShell): `$env:LLM_API_KEY="your-key"`

There are two optional settings:

- `LLM_MODEL`: defaults to `openai/gpt-oss-20b`
- `LLM_BASE_URL`: defaults to `https://api.groq.com/openai/v1`. Any OpenAI-compatible API should work, e.g. Gemini at `https://generativelanguage.googleapis.com/v1beta/openai`.

To check that your key works and see which models you can use:

```bash
python3 check_setup.py
```

## Running it

Full evaluation:

```bash
python3 run_eval.py
```

This runs the single-agent baseline, the self-refine baseline and the multi-agent system on all 20 problems. Results are saved to `results/results.json` after every problem. Free-tier rate limits can stop a run partway through; running the same command again picks up where it left off. Other options:

```bash
python3 run_eval.py --systems all         # also run the ablations
python3 run_eval.py --problems P01,P05    # only some problems
python3 run_eval.py --out other_dir       # separate folder, e.g. for another model
python3 run_eval.py --mock                # offline dry run with scripted responses
```

Watching the agents work on one problem:

```bash
python3 demo.py P15 --compare   # team vs. single agent on P15
python3 demo.py --list          # list all problems
python3 demo.py --mock          # offline, scripted (no API key needed)
```

Checking the benchmark itself (every reference solution passes its hidden tests and every empty stub fails them):

```bash
python3 validate_benchmark.py
```

## How the team works

```
spec ─► Planner (edge cases + algorithm) ─► Coder ─► code ─┐
  └──► Tester (writes tests from spec only, never sees code) ─┤
                                                               ▼
                    ┌──────── Executor runs Tester's tests on code
                    │  all pass? ─► done
                    ▼  failures
                 Debugger: fixes code, may DISPUTE tests it thinks are wrong
                    │ disputed tests
                    ▼
                 Arbiter (Planner): KEEP / DROP each disputed test
                    └──► repeat (max 3 rounds)
```

The Tester writes tests from the problem description only, so its tests aren't biased by the code. Sometimes a Tester's test is simply wrong. In that case the Debugger can dispute it instead of breaking working code to make it pass, and the Planner decides whether to keep or drop the test. The hidden tests are used only for the final score.

## Files

- `agents.py`: agent prompts, the collaboration loop, and the baselines
- `llm.py`: minimal client for OpenAI-compatible APIs, with retries and rate-limit handling
- `sandbox.py`: runs generated code against tests in a subprocess
- `problems.py`: the 20 problems, hidden tests and reference solutions
- `run_eval.py`: runs the experiment
- `demo.py`: live demo on a single problem
- `validate_benchmark.py`: sanity check for the hidden tests
- `check_setup.py`: checks your API key and lists available models
- `results/results.json`: my results with `openai/gpt-oss-20b`

## A note on the sandbox

`sandbox.py` runs generated code in a separate Python process with timeouts: 3 seconds per test and 30 seconds per run. The per-test limit only works on macOS/Linux. This catches crashes and infinite loops. It is not real security isolation. The code runs as your user, so it can read your files, use the network and see your environment variables (including your API key). That's fine for running model-generated benchmark solutions on your own machine. Don't use it for untrusted code without a container or VM.

## AI use

I used AI assistants during development, mainly to help write code and documentation. I designed the system and the experiments, ran the evaluation, and reviewed everything.
