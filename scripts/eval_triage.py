import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env", override=False)

if not os.getenv("LLM_API_KEY"):
    raise SystemExit("LLM_API_KEY is missing. Check your .env file.")

# Explicitly require real AI mode
os.environ["LLM_ENABLED"] = "true"
os.environ["LLM_STUB"] = "0"

from fastapi.testclient import TestClient
from main import app

cases = json.loads(
    (ROOT / "evals" / "cases.json").read_text(encoding="utf-8-sig")
)

client = TestClient(app)
correct = 0
failures = []
results = []

print("Prompt version: triage-v1")
print("Evaluation mode: REAL OPENROUTER MODEL")
print("Cases:", len(cases))
print()

for case in cases:
    try:
        response = client.post(
            "/triage",
            json={"text": case["text"]},
        )

        if response.status_code != 200:
            actual = f"HTTP {response.status_code}"
            passed = False
        else:
            actual = response.json()["category"]
            passed = actual == case["expected_category"]

    except Exception as exc:
        actual = f"ERROR: {type(exc).__name__}"
        passed = False

    results.append({
        "id": case["id"],
        "expected": case["expected_category"],
        "actual": actual,
        "passed": passed,
    })

    if passed:
        correct += 1
        print(f"Case {case['id']}: PASS - {actual}")
    else:
        failures.append(results[-1])
        print(f"Case {case['id']}: FAIL - expected {case['expected_category']}, got {actual}")

percentage = round(correct / len(cases) * 100, 1)

report = {
    "date": datetime.now(timezone.utc).isoformat(),
    "prompt_version": "triage-v1",
    "provider": "OpenRouter",
    "model": os.getenv("LLM_MODEL", "openrouter/free"),
    "mode": "real",
    "total_cases": len(cases),
    "correct": correct,
    "score_percent": percentage,
    "results": results,
}

(ROOT / "evals" / "results-latest.json").write_text(
    json.dumps(report, indent=2),
    encoding="utf-8",
)

print()
print(f"REAL MODEL EVALUATION: {correct}/{len(cases)} ({percentage}%)")
print("Report saved: evals/results-latest.json")
print("Failures:", json.dumps(failures))
