"""
Step 1 of 3: chooses and splits the photos for the disease model.

    python ml_models/disease/prepare_images.py

Needs in ml_models/work (not in Git, see ml_models/disease/README.md):
    pv/raw/color, pv/leaf-map.json    PlantVillage, laboratory photos
    plantdoc.zip                      PlantDoc, photos from fields and the web

Rules that keep the test honest:
  - Photos of the same leaf, and photos that look the same, stay in one part.
  - The test part of PlantDoc is used only for testing. A photo that looks like
    one of them, or like one of the 15 project photos, is not used for training.
"""

import hashlib
import io
import json
import random
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / "work"
PV = WORK / "pv" / "raw" / "color"
OWN = HERE.parent / "real_field_images"
SIZE = 256
MAX_PER_CLASS = 1300        # PlantVillage photos, so that no class dominates
OTHER_PER_FOLDER = 90       # photos of plants the model does not know
SAME_LOOK = 5               # of 64 bits may differ
SAME_PIXELS = 8             # of 255, mean difference between two small versions

CLASSES = {  # our name: (PlantVillage folder, PlantDoc folder)
    "corn_cercospora_leaf_spot": ("Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot", "Corn Gray leaf spot"),
    "corn_common_rust": ("Corn_(maize)___Common_rust_", "Corn rust leaf"),
    "corn_healthy": ("Corn_(maize)___healthy", None),
    "corn_northern_leaf_blight": ("Corn_(maize)___Northern_Leaf_Blight", "Corn leaf blight"),
    "pepper_bacterial_spot": ("Pepper,_bell___Bacterial_spot", "Bell_pepper leaf spot"),
    "pepper_healthy": ("Pepper,_bell___healthy", "Bell_pepper leaf"),
    "potato_early_blight": ("Potato___Early_blight", "Potato leaf early blight"),
    "potato_healthy": ("Potato___healthy", None),
    "potato_late_blight": ("Potato___Late_blight", "Potato leaf late blight"),
    "tomato_bacterial_spot": ("Tomato___Bacterial_spot", "Tomato leaf bacterial spot"),
    "tomato_early_blight": ("Tomato___Early_blight", "Tomato Early blight leaf"),
    "tomato_healthy": ("Tomato___healthy", "Tomato leaf"),
    "tomato_late_blight": ("Tomato___Late_blight", "Tomato leaf late blight"),
    "tomato_leaf_mold": ("Tomato___Leaf_Mold", "Tomato mold leaf"),
    "tomato_mosaic_virus": ("Tomato___Tomato_mosaic_virus", "Tomato leaf mosaic virus"),
    "tomato_septoria_leaf_spot": ("Tomato___Septoria_leaf_spot", "Tomato Septoria leaf spot"),
    "tomato_spider_mites": ("Tomato___Spider_mites Two-spotted_spider_mite", "Tomato two spotted spider mites leaf"),
    "tomato_target_spot": ("Tomato___Target_Spot", None),
    "tomato_yellow_leaf_curl_virus": ("Tomato___Tomato_Yellow_Leaf_Curl_Virus", "Tomato leaf yellow virus"),
}
OTHER = "background_other"
NAMES = sorted([OTHER, *CLASSES])
OUR_PLANTS = ("Tomato", "Potato", "Corn", "Pepper", "Bell_pepper")
OWN_LABELS = (("corn_rust", "corn_common_rust"), ("healthy_tomato", "tomato_healthy"), ("potato_ear", "potato_early_blight"),
              ("tomato_early", "tomato_early_blight"), ("tomato_l", "tomato_late_blight"), ("tomto_l", "tomato_late_blight"))


def look(image: Image.Image) -> np.uint64:
    """A 64-bit summary. Similar pictures get similar bits."""
    small = np.asarray(image.convert("L").resize((9, 8), Image.BILINEAR), dtype=np.int16)
    return np.packbits(small[:, 1:] > small[:, :-1]).view(np.uint64)[0]


def alike(one: np.uint64, many: np.ndarray) -> np.ndarray:
    return np.bitwise_count(many ^ one) <= SAME_LOOK if hasattr(np, "bitwise_count") else \
        np.unpackbits((many ^ one).view(np.uint8).reshape(-1, 8), axis=1).sum(axis=1) <= SAME_LOOK


def collect() -> list[dict]:
    chosen, random_ = [], random.Random(42)
    leaves = json.loads((WORK / "pv" / "leaf-map.json").read_text(encoding="utf-8"))

    def plantvillage(folder: str, label: str, most: int) -> None:
        files = sorted((PV / folder).iterdir())
        by_leaf = defaultdict(list)
        for file in files:
            known = leaves.get(file.stem.split("___", 1)[-1].lower(), [])
            leaf = next((entry for entry in known if entry.startswith(folder[:12])), f"{folder}/{file.name}")
            by_leaf[leaf].append(file)
        groups = sorted(by_leaf)
        random_.shuffle(groups)
        taken = 0
        for leaf in groups:
            if taken >= most:
                break
            chosen.extend(dict(source="pv", label=label, file=file, group=leaf) for file in by_leaf[leaf])
            taken += len(by_leaf[leaf])

    for label, (folder, _) in CLASSES.items():
        plantvillage(folder, label, MAX_PER_CLASS)
    for folder in sorted(PV.iterdir()):
        if not folder.name.startswith(OUR_PLANTS):
            plantvillage(folder.name, OTHER, OTHER_PER_FOLDER)

    labels = {doc: label for label, (_, doc) in CLASSES.items() if doc}
    with zipfile.ZipFile(WORK / "plantdoc.zip") as archive:
        for name in sorted(archive.namelist()):
            parts = name.split("/")
            if len(parts) != 4 or parts[1] not in ("train", "test") or not parts[3]:
                continue
            label = labels.get(parts[2]) or (None if parts[2].startswith(OUR_PLANTS) else OTHER)
            if label:
                chosen.append(dict(source="doc", label=label, file=name, group=f"doc/{name}", official=parts[1]))

    for file in sorted(OWN.iterdir()):
        label = next(value for start, value in OWN_LABELS if file.name.startswith(start))
        chosen.append(dict(source="own", label=label, file=file, group=f"own/{file.name}"))
    return chosen


def main() -> None:
    photos = collect()
    print("Chosen", len(photos))
    pixels = np.lib.format.open_memmap(WORK / "pixels.npy", "w+", np.uint8, (len(photos), SIZE, SIZE, 3))
    archive_bytes = {}
    with zipfile.ZipFile(WORK / "plantdoc.zip") as archive:
        for photo in photos:
            if photo["source"] == "doc":
                archive_bytes[photo["file"]] = archive.read(photo["file"])

    small = np.zeros((len(photos), 32, 32), dtype=np.int16)

    def load(number: int) -> bool:
        photo = photos[number]
        data = archive_bytes[photo["file"]] if photo["source"] == "doc" else photo["file"].read_bytes()
        photo["sha"] = hashlib.sha256(data).hexdigest()
        try:
            image = Image.open(io.BytesIO(data)).convert("RGB")
        except Exception:  # a broken file or not a picture
            return False
        photo["look"] = look(image)
        small[number] = np.asarray(image.convert("L").resize((32, 32), Image.BILINEAR))
        pixels[number] = np.asarray(image.resize((SIZE, SIZE), Image.BILINEAR))
        return True

    with ThreadPoolExecutor(8) as pool:
        readable = list(pool.map(load, range(len(photos))))
    pixels.flush()

    # Join photos that look the same. Between classes too: that is a label conflict.
    looks = np.array([photo.get("look", np.uint64(0)) for photo in photos], dtype=np.uint64)
    parent = list(range(len(photos)))

    def root(number: int) -> int:
        while parent[number] != number:
            parent[number] = parent[parent[number]]
            number = parent[number]
        return number

    first = {}
    for number, photo in enumerate(photos):
        parent[root(number)] = root(first.setdefault(photo["group"], number))
    # Different laboratory photos share one plain background and get similar bits, so
    # there the pixels must be almost the same too. Field photos are joined more easily.
    field = np.array([photo["source"] != "pv" for photo in photos])
    usable = np.array(readable)
    for number in np.flatnonzero(usable):
        near = np.flatnonzero(alike(looks[number], looks) & usable)
        if not field[number]:
            near = near[np.abs(small[near] - small[number]).mean(axis=(1, 2)) <= SAME_PIXELS]
        for other in near[near > number]:
            if field[number] == field[other]:
                parent[root(int(other))] = root(int(number))

    members = defaultdict(list)
    for number in np.flatnonzero(usable):
        members[root(int(number))].append(int(number))

    part = {}
    conflicts = 0
    order = sorted(members)
    random.Random(42).shuffle(order)
    count, total = defaultdict(Counter), Counter()
    for group in order:
        for number in members[group]:
            total[photos[number]["source"], photos[number]["label"]] += 1
    for group in order:
        numbers = members[group]
        kinds = {photos[number]["source"] for number in numbers}
        if "own" in kinds or any(photos[number].get("official") == "test" for number in numbers):
            # Test photos stay, everything that looks like them is left out
            for number in numbers:
                photo = photos[number]
                part[number] = "own" if photo["source"] == "own" else "field_test" if photo.get("official") == "test" else "left_out"
            continue
        if len({photos[number]["label"] for number in numbers}) > 1:
            conflicts += len(numbers)
            part.update(dict.fromkeys(numbers, "left_out"))
            continue
        key = photos[numbers[0]]["source"], photos[numbers[0]]["label"]
        shares = {"val": 0.15} if key[0] == "doc" else {"test": 0.15, "val": 0.15}
        choice = next((name for name, share in shares.items() if count[key][name] < share * total[key]), "train")
        count[key][choice] += len(numbers)
        for number in numbers:
            part[number] = choice if key[0] == "pv" or choice == "train" else "field_val"

    table = [dict(row=number, label=photos[number]["label"], source=photos[number]["source"], part=part[number],
                  name=Path(str(photos[number]["file"])).name, sha=photos[number]["sha"]) for number in sorted(part)]
    # The same file twice in the field test would count twice
    seen = set()
    for row in table:
        if row["part"] == "field_test":
            if row["sha"] in seen:
                row["part"] = "left_out"
            seen.add(row["sha"])
    (WORK / "photos.json").write_text(json.dumps(table), encoding="utf-8")

    summary = defaultdict(Counter)
    for row in table:
        summary[row["label"]][("field_" if row["source"] == "doc" and row["part"] == "train" else "") + row["part"]] += 1
    columns = ("train", "field_train", "val", "field_val", "test", "field_test", "own", "left_out")
    print("unreadable", len(photos) - int(usable.sum()), "| label conflicts left out", conflicts)
    print(f"{'':32}" + "".join(f"{name:>12}" for name in columns))
    for label in NAMES:
        print(f"{label:32}" + "".join(f"{summary[label][name]:12}" for name in columns))


if __name__ == "__main__":
    main()
