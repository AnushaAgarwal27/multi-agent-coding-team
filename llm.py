"""Minimal LLM client for any OpenAI-compatible chat endpoint (Groq, Gemini,
OpenAI, OpenRouter, local Ollama ...). No third-party packages required.

Configure with environment variables:
    LLM_API_KEY   your key
    LLM_BASE_URL  default https://api.groq.com/openai/v1
    LLM_MODEL     default openai/gpt-oss-20b
"""
import json
import os
import re
import time
import urllib.error
import urllib.request


class QuotaExhausted(Exception):
    """Daily token/request limit reached - stop and resume later."""


class LLM:
    def __init__(self, model=None, base_url=None, api_key=None, temperature=0.0):
        self.base_url = (base_url or os.environ.get("LLM_BASE_URL")
                         or "https://api.groq.com/openai/v1").rstrip("/")
        self.api_key = api_key or os.environ.get("LLM_API_KEY", "")
        self.model = model or os.environ.get("LLM_MODEL") or "openai/gpt-oss-20b"
        self.temperature = temperature
        self.calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0

    def stats(self):
        return {"calls": self.calls, "prompt_tokens": self.prompt_tokens,
                "completion_tokens": self.completion_tokens}

    def _post(self, path, body):
        req = urllib.request.Request(
            self.base_url + path, data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.api_key}",
                     "User-Agent": "multiagent-coder/1.0"})
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read().decode())

    def chat(self, system: str, user: str, max_tokens: int = 1200) -> str:
        body = {"model": self.model, "temperature": self.temperature,
                "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}]}
        if "gpt-oss" in self.model:
            # reasoning models: keep hidden reasoning short (saves quota) and
            # leave room for it, since reasoning tokens count toward max_tokens
            body["reasoning_effort"] = "low"
            body["max_tokens"] = max_tokens + 1500
        delay = 4
        for attempt in range(10):
            try:
                data = self._post("/chat/completions", body)
                break
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="replace")[:500]
                if e.code == 429 and re.search(r"per day|TPD|RPD", msg):
                    raise QuotaExhausted(msg) from None
                if e.code in (429, 500, 502, 503, 504) and attempt < 9:
                    wait = delay
                    m = re.search(r"try again in (?:(\d+)m)?([\d.]+)s", msg)
                    if m:
                        wait = int(m.group(1) or 0) * 60 + float(m.group(2)) + 1
                    ra = e.headers.get("retry-after") if e.headers else None
                    if ra and ra.replace(".", "").isdigit():
                        wait = max(wait, float(ra))
                    print(f"    [rate limit / server busy {e.code}] waiting {wait:.0f}s ...")
                    time.sleep(min(wait, 90))
                    delay = min(delay * 2, 60)
                    continue
                raise RuntimeError(f"LLM API error {e.code}: {msg}") from None
            except (urllib.error.URLError, TimeoutError) as e:
                if attempt < 9:
                    print(f"    [network error: {e}] retrying in {delay}s ...")
                    time.sleep(delay); delay = min(delay * 2, 60)
                    continue
                raise
        self.calls += 1
        usage = data.get("usage") or {}
        self.prompt_tokens += usage.get("prompt_tokens", 0) or 0
        self.completion_tokens += usage.get("completion_tokens", 0) or 0
        content = data["choices"][0]["message"].get("content") or ""
        # strip hidden reasoning some models emit
        return re.sub(r"<think>.*?</think>", "", content, flags=re.S).strip()


class MockLLM(LLM):
    """Offline stand-in used ONLY to test that the pipeline runs end-to-end.
    Its outputs are scripted and its results mean nothing scientifically."""

    def __init__(self):
        super().__init__(model="mock", api_key="mock")
        self._first_code = set()

    def chat(self, system, user, max_tokens=1200):
        from problems import PROBLEMS
        self.calls += 1
        self.prompt_tokens += len(user) // 4
        p = next((p for p in PROBLEMS if f"def {p['entry_point']}(" in user), PROBLEMS[0])
        ep = p["entry_point"]
        stub = f"```python\ndef {ep}(*args, **kwargs):\n    return None\n```"
        ref = f"```python\n{p['reference']}\n```"
        if "Planner" in system and "ARBITER" in user:
            out = "T4: DROP"
        elif "Planner" in system:
            out = "1. Handle edge cases.\n2. Implement."
        elif "Tester" in system:
            ones = [t for t in p["hidden_tests"] if "\n" not in t][:3]
            out = "```python\n" + "\n".join(ones) + f"\nassert {ep}('__bogus__') == 12345\n```"
        elif "Debugger" in system:
            out = "DISPUTED: T4\nReason: test 4 is not implied by spec.\n" + ref
        elif "Coder" in system:
            out = stub if ep not in self._first_code else ref
            self._first_code.add(ep)
        else:  # single-agent baselines
            out = ref if "Review" in user else stub
        self.completion_tokens += len(out) // 4
        return out
