"""
The only place that talks to Google Gemini. Its answers are optional: the caller
sets a time limit, checks the text and does without it if something fails.

Measured on 31 December 2026: gemini-3.5-flash-lite answered in 1 to 3 seconds,
the larger gemini-3.6-flash needed 17 to 20. So only small models are used.
"""

import logging

from google import genai

logger = logging.getLogger("uvicorn.error")

MODELS = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite")


async def ask(prompt: str, api_key: str, **config) -> str:
    """The answer, or "" if no model answers."""
    client = genai.Client(api_key=api_key)
    config = {"thinking_config": {"thinking_level": "minimal"}, **config}  # rewording needs no long thinking
    for model in MODELS:
        try:
            reply = await client.aio.models.generate_content(model=model, contents=prompt, config=config)
            return (reply.text or "").strip()
        except Exception as error:
            # The error text can contain parts of the request
            logger.warning("Gemini model %s failed: %s", model, type(error).__name__)
    return ""
