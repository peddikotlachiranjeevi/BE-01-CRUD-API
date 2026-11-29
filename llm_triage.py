import json
import os
import random
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from enum import Enum
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    OpenAI,
    RateLimitError,
)
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

load_dotenv()

router = APIRouter()

PROMPT_VERSION = "triage-v1"
MAX_ATTEMPTS = 4  # Initial call plus retries after 1s, 2s and 4s.


class Category(str, Enum):
    billing = "billing"
    bug = "bug"
    feature = "feature"
    other = "other"


class Urgency(str, Enum):
    low = "low"
    normal = "normal"
    high = "high"


class TriageInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=2000)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value):
        if not value.strip():
            raise ValueError("text must not be blank")
        return value.strip()


class TriageResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Category
    urgency: Urgency
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str = Field(min_length=1, max_length=240)


def disabled_fallback():
    return TriageResult(
        category=Category.other,
        urgency=Urgency.low,
        confidence=0.1,
        reason="AI triage is disabled; manual review is recommended.",
    )


def stub_triage(text: str):
    """Deterministic local mode; it does not call an AI provider."""
    value = text.lower()

    billing_words = (
        "bill", "billing", "payment", "charged", "charge",
        "refund", "invoice", "subscription",
    )
    bug_words = (
        "bug", "error", "crash", "broken", "not working",
        "failed", "failure", "cannot log in", "can't log in",
        "login fails",
    )
    feature_words = (
        "feature", "please add", "would like", "dark mode",
        "export to csv", "request",
    )
    urgent_words = (
        "urgent", "immediately", "down", "blocked",
        "charged twice", "cannot", "can't", "crash",
        "not working", "failed",
    )

    if any(word in value for word in billing_words):
        category = Category.billing
        reason = "The message concerns a payment or subscription issue."
    elif any(word in value for word in bug_words):
        category = Category.bug
        reason = "The message reports an application problem."
    elif any(word in value for word in feature_words):
        category = Category.feature
        reason = "The message requests a product feature."
    else:
        category = Category.other
        reason = "The message does not clearly fit another category."

    urgency = (
        Urgency.high if any(word in value for word in urgent_words)
        else Urgency.low if category == Category.other
        else Urgency.normal
    )

    confidence = 0.92 if category != Category.other else 0.38

    return TriageResult(
        category=category,
        urgency=urgency,
        confidence=confidence,
        reason=reason,
    )


def _retry_after_seconds(error, attempt: int) -> float:
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", {}) or {}
    value = headers.get("Retry-After")

    if value:
        try:
            return min(30.0, max(0.0, float(value)))
        except (TypeError, ValueError):
            try:
                retry_date = parsedate_to_datetime(value)
                if retry_date.tzinfo is None:
                    retry_date = retry_date.replace(tzinfo=timezone.utc)
                seconds = (retry_date - datetime.now(timezone.utc)).total_seconds()
                return min(30.0, max(0.0, seconds))
            except (TypeError, ValueError, OverflowError):
                pass

    return (2 ** attempt) + random.uniform(0.1, 0.5)


def _log_model_call(response, model: str, duration_ms: int, repair_attempt: int):
    usage = getattr(response, "usage", None)
    input_tokens = getattr(usage, "prompt_tokens", 0) or 0
    output_tokens = getattr(usage, "completion_tokens", 0) or 0

    try:
        input_rate = float(os.getenv("LLM_INPUT_PRICE_PER_1M_USD", "0"))
        output_rate = float(os.getenv("LLM_OUTPUT_PRICE_PER_1M_USD", "0"))
    except ValueError:
        input_rate = output_rate = 0.0

    estimated_cost = (
        input_tokens * input_rate + output_tokens * output_rate
    ) / 1_000_000

    print(json.dumps({
        "event": "llm_call",
        "prompt_version": PROMPT_VERSION,
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "duration_ms": duration_ms,
        "repair_attempt": repair_attempt,
        "estimated_cost_usd": round(estimated_cost, 8),
    }), flush=True)


def _complete(client, model: str, messages, repair_attempt: int) -> str:
    for attempt in range(MAX_ATTEMPTS):
        started = time.perf_counter()

        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.1,
                max_tokens=250,
            )

            duration_ms = int((time.perf_counter() - started) * 1000)
            _log_model_call(response, model, duration_ms, repair_attempt)

            content = response.choices[0].message.content
            return content or ""

        except (APITimeoutError, APIConnectionError):
            if attempt == MAX_ATTEMPTS - 1:
                raise
            time.sleep(_retry_after_seconds(None, attempt))

        except RateLimitError as error:
            if attempt == MAX_ATTEMPTS - 1:
                raise
            time.sleep(_retry_after_seconds(error, attempt))

        except APIStatusError as error:
            retryable = error.status_code == 429 or error.status_code >= 500
            if not retryable or attempt == MAX_ATTEMPTS - 1:
                raise
            time.sleep(_retry_after_seconds(error, attempt))

    raise RuntimeError("AI provider retry limit reached")


def _parse_json(raw: str):
    cleaned = raw.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    start = cleaned.find("{")
    if start < 0:
        raise ValueError("The model response did not contain a JSON object.")

    result, _ = json.JSONDecoder().raw_decode(cleaned[start:])

    if not isinstance(result, dict):
        raise ValueError("The model response must be a JSON object.")

    return result


def _quarantine(text: str, raw: str, error: str):
    folder = Path("logs")
    folder.mkdir(parents=True, exist_ok=True)

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prompt_version": PROMPT_VERSION,
        "input": text,
        "raw_model_output": raw,
        "validation_error": error,
    }

    with (folder / "quarantine.jsonl").open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


@router.post("/triage", response_model=TriageResult)
def triage(payload: TriageInput):
    enabled = os.getenv("LLM_ENABLED", "true").lower() not in {
        "0", "false", "no", "off"
    }

    if not enabled:
        return disabled_fallback()

    stub = os.getenv("LLM_STUB", "1").lower() in {"1", "true", "yes"}
    if stub:
        return stub_triage(payload.text)

    api_key = os.getenv("LLM_API_KEY", "").strip()
    if not api_key or api_key.lower() in {"replace_me", "your_api_key"}:
        raise HTTPException(
            status_code=503,
            detail="LLM_API_KEY is not configured. Configure a provider key or enable LLM_STUB.",
        )

    base_url = os.getenv("LLM_BASE_URL", "https://openrouter.ai/api/v1")
    model = os.getenv("LLM_MODEL", "openrouter/free")

    prompt_path = Path(__file__).parent / "prompts" / "triage-v1.md"
    try:
        system_prompt = prompt_path.read_text(encoding="utf-8")
    except OSError:
        raise HTTPException(status_code=500, detail="Versioned triage prompt is missing.")

    client = OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=30.0,
        max_retries=0,
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": json.dumps({"text": payload.text}, ensure_ascii=False),
        },
    ]

    raw = ""

    try:
        for repair_attempt in range(2):
            raw = _complete(client, model, messages, repair_attempt)

            try:
                parsed = _parse_json(raw)
                return TriageResult.model_validate(parsed)

            except (ValueError, ValidationError) as error:
                if repair_attempt == 0:
                    messages.extend([
                        {"role": "assistant", "content": raw},
                        {
                            "role": "user",
                            "content": (
                                "Your previous answer was rejected. "
                                f"Validation error: {str(error)[:1000]}. "
                                "Return only corrected JSON matching the system schema. "
                                "Do not add Markdown or extra fields."
                            ),
                        },
                    ])
                    continue

                _quarantine(payload.text, raw, str(error))
                raise HTTPException(
                    status_code=422,
                    detail="The model returned invalid output after one repair. Output was quarantined.",
                )

    except HTTPException:
        raise
    except APITimeoutError:
        raise HTTPException(status_code=504, detail="AI provider timed out after retries.")
    except RateLimitError:
        raise HTTPException(status_code=503, detail="AI provider rate limit reached after retries.")
    except APIConnectionError:
        raise HTTPException(status_code=502, detail="Could not connect to the AI provider.")
    except APIStatusError as error:
        if error.status_code in (401, 403):
            raise HTTPException(
                status_code=502,
                detail=f"AI provider authentication or permission error (HTTP {error.status_code}).",
            )
        raise HTTPException(
            status_code=502,
            detail=f"AI provider request failed (HTTP {error.status_code}).",
        )
    except Exception as error:
        print(json.dumps({
            "event": "llm_error",
            "error_type": type(error).__name__,
        }), flush=True)
        raise HTTPException(status_code=502, detail="AI processing failed.")
