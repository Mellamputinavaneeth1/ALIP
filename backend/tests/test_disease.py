"""Module 3: disease detection. The model's quality is measured by ml_models/disease, not here."""

import io
import json
import re

import pytest
from PIL import Image

from services import disease_guide, disease_service
from services.disease_decision import OTHER, crop_of, decide

needs_model = pytest.mark.skipif(disease_service.MODEL is None, reason="data/disease_model.pt is not in the repository")
CROPS = ("tomato", "potato", "corn", "pepper")


def photo(size=(300, 300), kind="PNG", color=None, exif=None):
    """A picture of one colour, or with a pattern."""
    data = io.BytesIO()
    image = Image.new("RGB", size, color) if color else Image.effect_noise(size, 60).convert("RGB")
    image.save(data, kind, **({"exif": exif} if exif else {}))
    return data.getvalue()


def send(client, user, content, name="leaf.png", kind="image/png", crop="tomato", **form):
    return client.post("/disease/predict", files={"file": (name, content, kind)}, data={"crop": crop, **form}, headers=user["headers"])


@pytest.fixture(autouse=True)
def no_old_scans(monkeypatch):
    from services import disease_scan_store
    monkeypatch.setattr(disease_scan_store, "_in_memory", [])


@pytest.fixture
def answer(monkeypatch):
    """Makes the model give fixed probabilities. "Possible" starts at 0.5 and "likely" at 0.8."""
    def set_answer(**chances):
        monkeypatch.setattr(disease_service, "MODEL", object())
        monkeypatch.setattr(disease_service, "INFO", {
            "min_confidence": 0.5, "likely_confidence": 0.8, "version": "test", "no_field_test": ["tomato_target_spot"],
            "shown_to_user": {"likely": {"photos": 30, "right": 25}}})
        every = dict.fromkeys([OTHER, *disease_guide.GUIDE], 0.0)
        monkeypatch.setattr(disease_service, "classify", lambda image: {**every, **chances})
    return set_answer


# --- What the farmer gets ----------------------------------------------------

def test_a_likely_disease_comes_with_products_and_the_safety_list(client, new_user, answer):
    farmer = new_user("farmer")
    answer(tomato_late_blight=0.80, tomato_early_blight=0.12, background_other=0.08)
    result = send(client, farmer, photo(), location="Guntur").json()
    assert (result["outcome"], result["certainty"], result["disease"]) == ("disease", "likely", "Tomato - Late Blight")
    assert result["urgency"] == "today" and result["signs"] and result["actions"] and result["prevention"]
    assert [other["disease"] for other in result["alternatives"]] == ["Tomato - Early Blight"]
    assert result["products"] and all(product["page"] and product["url"] for product in result["products"])
    assert result["safety"] == disease_guide.SAFETY and result["list_date"] and result["poison_line"]["number"]
    assert result["helpline"]["number"] == "1800-180-1551" and result["tested"] == {"photos": 30, "right": 25}
    assert "confidence" not in result

    mine = client.get("/disease/active-scans/Guntur", headers=farmer["headers"]).json()["scans"]
    assert [scan["scan_id"] for scan in mine] == [result["scan_id"]]
    assert mine[0]["created_at"].endswith("+00:00")  # without a time zone the app shows the wrong day
    assert client.get("/disease/active-scans/all", headers=new_user("farmer")["headers"]).json()["count"] == 0


@pytest.mark.parametrize("name", [name for name in disease_guide.GUIDE if not name.endswith("_healthy")])
def test_a_possible_disease_never_names_a_product(client, farmer, answer, name):
    crop = crop_of(name)
    answer(**{name: 0.7, f"{crop}_healthy": 0.3})
    result = send(client, farmer, photo(), crop=crop).json()
    assert result["certainty"] == "possible" and result["products"] == [] and result["safety"] == []
    assert "not sure enough" in result["treatment"] and result["tested"] is None


def test_late_blight_as_second_choice_is_mentioned(client, farmer, answer):
    answer(tomato_early_blight=0.7, tomato_late_blight=0.3)
    assert send(client, farmer, photo()).json()["late_blight_possible"]


def test_a_healthy_leaf_is_not_shown_as_a_disease(client, new_user, answer):
    farmer = new_user("farmer")
    answer(corn_healthy=0.95, corn_common_rust=0.05)
    result = send(client, farmer, photo(), crop="corn").json()
    assert result["outcome"] == "healthy" and result["treatment"] is None and result["products"] == []
    assert client.get("/disease/active-scans/all", headers=farmer["headers"]).json()["count"] == 0


def test_a_class_without_field_photos_says_so(client, farmer, answer):
    answer(tomato_target_spot=0.9, tomato_healthy=0.1)
    assert send(client, farmer, photo()).json()["field_tested"] is False


@pytest.mark.parametrize("outcome, crop, chances", [
    ("unclear", "tomato", {"tomato_late_blight": 0.45, "tomato_early_blight": 0.35, "tomato_healthy": 0.2}),
    ("other_plant", "tomato", {OTHER: 0.6, "tomato_healthy": 0.4}),
    ("wrong_crop", "tomato", {"potato_late_blight": 0.85, "tomato_late_blight": 0.15}),
])
def test_other_outcomes_name_no_disease(client, farmer, answer, outcome, crop, chances):
    answer(**chances)
    result = send(client, farmer, photo(), crop=crop).json()
    assert result["outcome"] == outcome and result["message"] and result["helpline"]
    assert not {"disease", "raw_class", "products", "scan_id"} & set(result)
    assert "blight" not in json.dumps(result).lower()


def test_the_chosen_crop_decides_between_look_alikes():
    chances = {"potato_late_blight": 0.5, "tomato_late_blight": 0.4, "tomato_healthy": 0.1}
    result = decide(chances, "tomato", 0.5, None)
    assert result["ranked"][0] == ("tomato_late_blight", pytest.approx(0.8))
    assert result["certainty"] == "possible"  # there is no "likely" without a tested limit


def test_only_farmers_can_use_it_and_the_crop_is_needed(client, broker, farmer):
    assert send(client, broker, photo()).status_code == 403
    assert send(client, farmer, photo(), crop="apple").status_code == 422


def test_farmers_rate_only_their_own_results(client, new_user, answer):
    farmer = new_user("farmer")
    answer(tomato_healthy=1.0)
    url = f"/disease/scan/{send(client, farmer, photo()).json()['scan_id']}/feedback"
    assert client.post(url, json={"answer": "no"}, headers=farmer["headers"]).status_code == 200
    assert client.post(url, json={"answer": "no"}, headers=new_user("farmer")["headers"]).status_code in (404, 503)  # 503 without MongoDB
    assert client.post(url, json={"answer": "maybe"}, headers=farmer["headers"]).status_code == 422
    assert client.post(url, json={"answer": "yes"}).status_code in (401, 403)


def test_the_result_reaches_the_weather_plan_without_product_names():
    from services import disease_weather
    for name, guide in disease_guide.GUIDE.items():
        plan, = disease_weather.action_plans([{"disease": guide["name"], "crop": "tomato", "certainty": "likely"}], 25, 60, [],
                                             {"available": False})
        assert plan["certainty"] == "likely"
        assert ("No chemical cures" in plan["spray_action"]) == (guide["cause"] == "virus"), name
    texts = [rule["action"] for rules in disease_weather.CROP_DISEASE_RULES.values() for rule in rules]
    texts += [text for care in disease_weather._CARE for text in care[1:]]
    assert not re.search(r"mancozeb|metalaxyl|cymoxanil|copper|azole|strobi|abamectin|neem|thalonil|immediately|every \d", " ".join(texts), re.I)


# --- Bad input and missing model --------------------------------------------

def test_no_diagnosis_without_the_trained_model(client, farmer, monkeypatch):
    monkeypatch.setattr(disease_service, "MODEL", None)
    reply = send(client, farmer, photo())
    assert reply.status_code == 503 and reply.json() == {"detail": disease_service.NOT_READY}


def test_only_the_tested_model_file_is_loaded(monkeypatch, tmp_path):
    model, info = tmp_path / "model.pt", tmp_path / "info.json"
    monkeypatch.setattr(disease_service, "MODEL_PATH", model)
    monkeypatch.setattr(disease_service, "INFO_PATH", info)
    assert disease_service.load_model() == (None, {})
    model.write_bytes(b"another file")
    info.write_text(json.dumps({"sha256": "0" * 64, "classes": []}))
    assert disease_service.load_model() == (None, {})


def test_bad_photos_are_refused(client, farmer, answer, monkeypatch):
    answer(tomato_healthy=1.0)
    assert send(client, farmer, b"not a photo").status_code == 400
    assert send(client, farmer, b"text", "a.txt", "text/plain").status_code == 400
    small = send(client, farmer, photo((149, 900)))
    assert small.status_code == 400 and "too small" in small.json()["detail"]
    monkeypatch.setattr(disease_service, "MAX_PIXELS", 299 * 300)
    reply = send(client, farmer, photo())
    assert reply.status_code == 400 and "too many pixels" in reply.json()["detail"]


def test_internal_errors_stay_in_the_log(client, farmer, answer, monkeypatch):
    def broken(image):
        raise RuntimeError(r"C:\secret\path")
    answer(tomato_healthy=1.0)
    monkeypatch.setattr(disease_service, "classify", broken)
    reply = send(client, farmer, photo())
    assert reply.status_code == 500 and "secret" not in reply.text


def test_photos_from_a_turned_phone_are_turned_back():
    exif = Image.Exif()
    exif[0x0112] = 6  # saved lying on its side
    assert disease_service.read_photo(photo((500, 250), "JPEG", exif=exif.tobytes())).size == (250, 500)


def test_photo_hints():
    look = lambda color: disease_service.photo_problems(Image.new("RGB", (900, 700), color))
    assert look("black") == ["dark", "blurred"] and look("white") == ["bright", "blurred"]
    assert "small" in disease_service.photo_problems(Image.new("RGB", (900, 200)))
    noise = Image.effect_noise((900, 700), 60).convert("RGB")
    assert disease_service.photo_problems(noise) == []


def test_plain_pictures_are_unclear(client, farmer, answer):
    answer(tomato_late_blight=1.0)
    result = send(client, farmer, photo(color="white")).json()
    assert result["outcome"] == "unclear" and "disease" not in result


# --- Advice ------------------------------------------------------------------

def test_advice_is_complete_and_has_no_unsourced_numbers():
    for name, guide in disease_guide.GUIDE.items():
        text = " ".join([*guide["signs"], *guide["actions"], *guide["prevention"], guide["ask"] or "", guide["note"] or ""])
        assert not re.search(r"\d|%|yield", text), name
        assert guide["name"].split(" - ")[0].lower() == crop_of(name) in CROPS
        if name.endswith("_healthy"):
            assert not guide["products"] and guide["cause"] is None
        else:
            assert len(guide["signs"]) >= 2 and guide["urgency"] in disease_guide.URGENCY
            assert bool(guide["products"]) != bool(guide["ask"]), name  # a product, or who to ask
        if guide["cause"] == "virus":
            assert "No chemical cures" in guide["ask"]


def test_products_that_are_not_approved_or_unclear_are_never_named():
    named = {name: " ".join(product["name"] for product in guide["products"]).lower() for name, guide in disease_guide.GUIDE.items()}
    for name in ("pepper_bacterial_spot", "tomato_bacterial_spot", "tomato_target_spot", "corn_cercospora_leaf_spot",
                 "tomato_mosaic_virus", "tomato_yellow_leaf_curl_virus"):
        assert named[name] == ""
    assert "mancozeb" not in named["corn_common_rust"]
    assert not re.search("mycin|cycline", " ".join(named.values()))


@pytest.mark.parametrize("text, kept", [
    ("Dark spots appear on older leaves. Wet leaves help it spread.", True),
    ("Spray mancozeb today.", False), ("Use a fungicide.", False), ("You will lose 40% of the crop.", False), ("", False),
    ("It spreads faster in warm weather.", False), ("Take one shot of the leaf.", True),
])
def test_gemini_cannot_add_medicines_numbers_or_climate(monkeypatch, text, kept):
    import asyncio
    from types import SimpleNamespace

    async def generate_content(**_):
        return SimpleNamespace(text=text)
    fake = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
    monkeypatch.setenv("GEMINI_API_KEY", "test-value")
    monkeypatch.setattr(disease_service.gemini.genai, "Client", lambda api_key: fake)
    found = asyncio.run(disease_service._explain(disease_guide.GUIDE["tomato_early_blight"]))
    assert found == (text if kept else None)


# --- The real model file -----------------------------------------------------

@needs_model
def test_model_classes_and_advice_match():
    assert set(disease_service.INFO["classes"]) == {OTHER, *disease_guide.GUIDE}
    chances = disease_service.classify(Image.new("RGB", (300, 200), "green"))
    assert len(chances) == 20 and sum(chances.values()) == pytest.approx(1, abs=1e-4)


@needs_model
def test_plain_pictures_get_no_diagnosis(client, farmer):
    for color in ("white", "black", "blue"):
        for crop in CROPS:
            assert "disease" not in send(client, farmer, photo(color=color), crop=crop).json(), (color, crop)
