"""
Optional: lets Gemini reword the weather insights in simpler language.

The insights are always created by services/weather_rules.py. Gemini never sees
the safety results, and its text is used only if it keeps every number and the
same advice words. In any other case the original sentences are shown.
"""

import asyncio
import json
import logging
import os
import re
import time

from google import genai

logger = logging.getLogger("uvicorn.error")

MODELS = ("gemini-3.6-flash", "gemini-3.5-flash-lite")
TIMEOUT_SECONDS = 4
CACHE_SECONDS = 30 * 60
MAX_CACHED = 200

PROMPT = """Reword each sentence for a farmer in India, in simple English.
Keep the meaning, the order and every number. Add no advice, product or fact.
Reply only with a JSON list of strings, one for each input string.

"""

# Words that carry advice. A reworded sentence must use exactly the same ones.
ADVICE_WORDS = ("safe", "spray", "irrigat", "fertili", "harvest", "avoid", "delay", "postpone",
                "stop", "skip", "not", "no", "never", "must", "should", "apply")

_cache: dict[tuple, tuple[float, list[str]]] = {}


def clear_cache() -> None:
    _cache.clear()


def _numbers(text: str) -> list[str]:
    return sorted(re.findall(r"\d+(?:\.\d+)?", text))


def _advice(text: str) -> set[str]:
    words = re.findall(r"[a-z]+", text.lower().replace("n't", " not"))
    return {
        advice for advice in ADVICE_WORDS
        if any(word == advice or (len(advice) > 3 and advice in word) for word in words)
    }


def keeps_meaning(original: list[str], reworded) -> bool:
    return (
        isinstance(reworded, list)
        and len(reworded) == len(original)
        and all(
            isinstance(new, str) and 0 < len(new) <= 300
            and _numbers(new) == _numbers(old) and _advice(new) == _advice(old)
            for old, new in zip(original, reworded)
        )
    )


async def _ask_gemini(sentences: list[str], api_key: str) -> str:
    client = genai.Client(api_key=api_key)
    for model in MODELS:
        try:
            reply = await client.aio.models.generate_content(
                model=model, contents=PROMPT + json.dumps(sentences, ensure_ascii=False),
                config={"response_mime_type": "application/json"},
            )
            return reply.text or ""
        except Exception as error:
            logger.warning("Gemini model %s failed: %s", model, type(error).__name__)
    return ""


async def reword(sentences: list[str]) -> tuple[list[str], str]:
    """(sentences, source), where source is "gemini" or "rules"."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not sentences or not api_key or api_key == "YOUR_GEMINI_API_KEY":
        return sentences, "rules"

    key = tuple(sentences)
    cached = _cache.get(key)
    if cached and cached[0] > time.monotonic():
        return cached[1], "gemini" if cached[1] != sentences else "rules"

    result = sentences
    try:
        reworded = json.loads(await asyncio.wait_for(_ask_gemini(sentences, api_key), TIMEOUT_SECONDS))
        if keeps_meaning(sentences, reworded):
            result = reworded
        else:
            logger.warning("Gemini wording was rejected because it changed the meaning")
    except Exception as error:
        logger.warning("Gemini wording is not available: %s", type(error).__name__)

    # Failures are kept too, so a slow Gemini does not delay every request.
    if len(_cache) >= MAX_CACHED:
        _cache.clear()
    _cache[key] = (time.monotonic() + CACHE_SECONDS, result)
    return result, "gemini" if result != sentences else "rules"
