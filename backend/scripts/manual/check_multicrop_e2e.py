"""
Sends the 15 project photos through the app's disease detection.

    python scripts/manual/check_multicrop_e2e.py

Needs data/disease_model.pt. The automatic tests are in tests/test_disease.py.
"""

import asyncio
import os
import sys
import tempfile
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
# No database, keys or internet are needed here
os.environ.update(STORAGE_MODE="local", LOCAL_DATA_DIR=tempfile.mkdtemp(prefix="alip-check-"),
                  SECRET_KEY="only-for-this-check-0123456789abcdef", GEMINI_API_KEY="", WEATHER_API_KEY="")

from services.disease_service import predict_disease  # noqa: E402

PHOTOS = BACKEND_DIR.parent / "ml_models" / "real_field_images"
EXPECTED = {  # start of the file name: class
    "corn_rust": "corn_common_rust", "healthy_tomato": "tomato_healthy", "potato_ear": "potato_early_blight",
    "tomato_early": "tomato_early_blight", "tomato_l": "tomato_late_blight", "tomto_l": "tomato_late_blight",
}


async def main() -> None:
    right = wrong = refused = 0
    for file in sorted(PHOTOS.iterdir()):
        expected = next(name for start, name in EXPECTED.items() if file.name.startswith(start))
        result = await predict_disease(file.read_bytes(), expected.split("_")[0])
        if result.get("outcome") not in ("disease", "healthy"):
            refused += 1
            print(f"no answer  {file.name:30} {result.get('outcome') or result['error']}")
            continue
        correct = result["raw_class"] == expected
        right, wrong = right + correct, wrong + (not correct)
        print(f"{'right' if correct else 'WRONG':10} {file.name:30} {result['disease']} ({result['certainty']})")
    print(f"\nright {right}, wrong {wrong}, no answer {refused}")


if __name__ == "__main__":
    asyncio.run(main())
