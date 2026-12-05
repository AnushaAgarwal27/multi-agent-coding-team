"""Check that your API key works and list the models you can use.

    python check_setup.py
"""
import json
import urllib.request

from llm import LLM

llm = LLM()
print("Base URL:", llm.base_url)
print("Model   :", llm.model)
if not llm.api_key:
    raise SystemExit("LLM_API_KEY is not set. See README.md.")
try:
    req = urllib.request.Request(llm.base_url + "/models", headers={
        "Authorization": f"Bearer {llm.api_key}", "User-Agent": "multiagent-coder/1.0"})
    models = [m["id"] for m in json.loads(urllib.request.urlopen(req, timeout=30).read())["data"]]
    print("\nModels available to you:")
    for m in sorted(models):
        print("  ", m)
    if llm.model not in models:
        print(f"\n!! '{llm.model}' is not in that list. Set LLM_MODEL to one of the above"
              " (e.g. openai/gpt-oss-20b on Groq).")
except Exception as e:
    print("Could not list models:", e)

print("\nTest call ...")
print("Reply:", llm.chat("You are terse.", "Say OK.", max_tokens=50))
print("\nAll good - run:  python run_eval.py")
