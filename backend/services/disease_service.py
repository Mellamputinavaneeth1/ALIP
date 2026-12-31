"""
Finds plant diseases on a photo of a leaf.

The model is trained by the scripts in ml_models/disease. Its file is used only
if it is exactly the file that data/disease_model_info.json describes. Without
it there is no diagnosis: an untrained model would invent one.
"""

import asyncio
import hashlib
import io
import json
import logging
import os
import re
from pathlib import Path

import numpy as np
import torch
from google import genai
from PIL import Image, ImageOps
from torch import nn
from torchvision import transforms
from torchvision.models import efficientnet_b0

from services import disease_guide
from services.disease_decision import decide
from services.weather_service import get_weather

logger = logging.getLogger("uvicorn.error")

DATA = Path(__file__).resolve().parents[1] / "data"
MODEL_PATH = DATA / "disease_model.pt"
INFO_PATH = DATA / "disease_model_info.json"

MAX_PIXELS = 40_000_000      # a small file can unpack into a huge picture
GEMINI_SECONDS = 8
GEMINI_MODELS = ("gemini-3.6-flash", "gemini-3.5-flash-lite")

NOT_READY = "Disease detection is not available yet, because its trained model is missing."
UNREADABLE = "This file is not a photo that can be read."
TOO_SMALL = "This photo is too small. Please use the original photo from the camera."
TOO_MANY_PIXELS = "This photo has too many pixels. Please use a smaller one."
MIN_SIDE, SMALL = 150, 224   # pixels. The model sees 224, so smaller photos get a hint

# Our own starting values. No tested limits for leaf photos were found, so these
# only add a hint. A smooth, healthy leaf can look blurred to such a check.
DARK, BRIGHT, BLURRED = 40, 235, 25

# Spread of the brightness. The lowest of 5,593 leaf photos was 10.6. The model gives
# even a white picture a disease name, so plain pictures never reach it.
PLAIN = 8

MESSAGES = {
    "unclear": "We cannot tell from this photo.",
    "other_plant": "We cannot check this plant yet. ALIP knows leaves of tomato, potato, corn and pepper.",
    "wrong_crop": "This looks like a {looks_like} leaf. Did you choose the right crop?",
}

# The same steps as in training
transform = transforms.Compose([
    transforms.Resize((256, 256)),
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


def load_model() -> tuple[nn.Module | None, dict]:
    if not MODEL_PATH.exists() or not INFO_PATH.exists():
        logger.warning("Disease detection is off: the model file is missing")
        return None, {}
    info = json.loads(INFO_PATH.read_text(encoding="utf-8"))
    data = MODEL_PATH.read_bytes()
    if hashlib.sha256(data).hexdigest() != info["sha256"]:
        logger.error("Disease detection is off: the model file is not the one that was tested")
        return None, {}
    try:
        model = efficientnet_b0(weights=None)
        model.classifier = nn.Sequential(nn.Dropout(0.4), nn.Linear(model.classifier[1].in_features, len(info["classes"])))
        weights = torch.load(io.BytesIO(data), map_location="cpu", weights_only=True)
        model.load_state_dict({name: value.float() if value.is_floating_point() else value for name, value in weights.items()})
    except Exception as error:
        logger.error("Disease detection is off: the model file does not load (%s)", type(error).__name__)
        return None, {}
    return model.eval(), info


MODEL, INFO = load_model()


def read_photo(data: bytes) -> Image.Image:
    """Raises ValueError with a message for the user."""
    try:
        image = Image.open(io.BytesIO(data))
        pixels, side = image.width * image.height, min(image.size)
        if pixels <= MAX_PIXELS and side >= MIN_SIDE:
            return ImageOps.exif_transpose(image).convert("RGB")  # phones save the turn separately
    except Exception:
        raise ValueError(UNREADABLE) from None
    raise ValueError(TOO_MANY_PIXELS if pixels > MAX_PIXELS else TOO_SMALL)


def photo_problems(image: Image.Image) -> list[str]:
    """Hints for a better photo: small, dark, bright, blurred."""
    small = image.convert("L")
    small.thumbnail((500, 500))  # one size, so that photos from different phones can be compared
    grey = np.asarray(small, dtype=np.float32)
    edges = grey[1:-1, :-2] + grey[1:-1, 2:] + grey[:-2, 1:-1] + grey[2:, 1:-1] - 4 * grey[1:-1, 1:-1]
    found = {"small": min(image.size) < SMALL, "dark": grey.mean() < DARK, "bright": grey.mean() > BRIGHT, "blurred": edges.var() < BLURRED}
    return [name for name, problem in found.items() if problem]


def is_plain(image: Image.Image) -> bool:
    return np.asarray(image.convert("L").resize((256, 256)), dtype=np.float32).std() < PLAIN


def classify(image: Image.Image) -> dict[str, float]:
    """The probability of every class."""
    with torch.no_grad():
        scores = MODEL(transform(image).unsqueeze(0))[0]
    return dict(zip(INFO["classes"], torch.softmax(scores / INFO["temperature"], dim=0).tolist()))


def _failure(status_code: int, message: str) -> dict:
    return {"success": False, "status_code": status_code, "error": message}


async def _weather(location: str | None) -> dict | None:
    if not location or not location.strip():
        return None
    try:
        result = await get_weather(location.strip())
        return result["weather"] if result.get("success") else None
    except Exception as error:
        logger.warning("No weather for the disease result: %s", type(error).__name__)
        return None


async def _explain(guide: dict, weather: dict | None) -> str | None:
    """A few extra sentences from Gemini. They never replace the advice."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "YOUR_GEMINI_API_KEY":
        return None
    now = f" The weather is {weather['temperature']} °C with {weather['humidity']}% humidity." if weather else ""
    prompt = (f"A farmer in India may have this plant problem: {guide['name']} ({guide['cause']}).{now} In at most four short "
              "sentences of simple English, explain what it looks like and what helps it spread. Do not name any medicine, "
              "dose, number, percentage or loss, and do not say that the diagnosis is certain. Plain text only.")

    async def ask() -> str:
        client = genai.Client(api_key=api_key)
        for model in GEMINI_MODELS:
            try:
                reply = await client.aio.models.generate_content(model=model, contents=prompt)
                return (reply.text or "").strip()
            except Exception as error:
                logger.warning("Gemini model %s failed: %s", model, type(error).__name__)
        return ""

    try:
        text = await asyncio.wait_for(ask(), GEMINI_SECONDS)
    except Exception as error:
        logger.warning("No Gemini explanation: %s", type(error).__name__)
        return None
    return text if text and len(text) < 900 and not re.search(r"\d|spray|cide\b|chemical|medicine|antibiotic|mycin|zeb\b|copper", text, re.I) else None


def _result(decision: dict) -> dict:
    """The part of the answer that comes from the advice table."""
    name, _ = decision["ranked"][0]
    guide = disease_guide.GUIDE[name]
    sick, likely = decision["outcome"] == "disease", decision["certainty"] == "likely"
    others = [other for other, chance in decision["ranked"][1:] if chance >= 0.1][:2]
    products = guide["products"] if likely else []
    if not sick:
        treatment = None
    elif not likely:
        treatment = "ALIP is not sure enough to name a product. Compare the signs and ask an expert first."
    else:
        treatment = guide["ask"] or "The government list has these products for this crop and disease:"
    return {
        "raw_class": name, "disease": guide["name"], "crop": name.split("_")[0].title(),
        "certainty": decision["certainty"], "cause": guide["cause"], "signs": guide["signs"], "note": guide["note"],
        "alternatives": [{"disease": disease_guide.GUIDE[other]["name"], "signs": disease_guide.GUIDE[other]["signs"]} for other in others],
        "late_blight_possible": any("late_blight" in other for other in others),
        "actions": guide["actions"], "prevention": guide["prevention"],
        "urgency": guide["urgency"], "urgency_text": disease_guide.URGENCY.get(guide["urgency"]),
        "treatment": treatment, "products": products, "list_date": disease_guide.LIST_DATE if products else None,
        "safety": disease_guide.SAFETY if products else [], "poison_line": disease_guide.POISON_LINE if products else None,
        "disclaimer": disease_guide.DISCLAIMER,
        "tested": INFO.get("shown_to_user", {}).get(decision["certainty"]),
        "field_tested": name not in INFO.get("no_field_test", []),
    }


async def predict_disease(data: bytes, crop: str, location: str | None = None) -> dict:
    if MODEL is None:
        return _failure(503, NOT_READY)
    try:
        image = await asyncio.to_thread(read_photo, data)
    except ValueError as error:
        return _failure(400, str(error))
    try:
        problems = await asyncio.to_thread(photo_problems, image)
        plain = await asyncio.to_thread(is_plain, image)
        chances = {} if plain else await asyncio.to_thread(classify, image)
    except Exception:
        logger.exception("Disease detection failed")  # details stay in the log
        return _failure(500, "This is not about your crop or your photo. Please try again.")

    decision = {"outcome": "unclear"} if plain else decide(chances, crop, INFO["min_confidence"], INFO.get("likely_confidence"))
    answer = {"success": True, "outcome": decision["outcome"], "photo_problems": problems,
              "helpline": disease_guide.HELPLINE, "model_version": INFO["version"]}
    if decision["outcome"] in MESSAGES:
        return {**answer, "message": MESSAGES[decision["outcome"]].format(**decision), "looks_like": decision.get("looks_like")}

    result = _result(decision)
    weather = await _weather(location)
    explanation = await _explain(disease_guide.GUIDE[result["raw_class"]], weather) if decision["outcome"] == "disease" else None
    return {**answer, **result, "weather": weather, "explanation": explanation}
