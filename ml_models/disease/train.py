"""
Step 2 of 3: trains EfficientNet-B0 on the prepared photos. Needs a graphics card.

    python ml_models/disease/train.py --name final

The best state is chosen on the validation photos, half laboratory and half
field. The test photos are not read here.
"""

import argparse
import json
import math
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import f1_score
from torch import nn
from torchvision.models import efficientnet_b0

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / "work"
WEIGHTS = WORK / "efficientnet_b0_rwightman-7f5810bc.pth"
SIZE = 224
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
DEVICE = "cuda"


def build(classes: int) -> nn.Module:
    model = efficientnet_b0(weights=None)
    model.load_state_dict(torch.load(WEIGHTS, map_location="cpu", weights_only=True))
    model.classifier = nn.Sequential(nn.Dropout(0.4), nn.Linear(model.classifier[1].in_features, classes))
    return model


def normalise(batch: torch.Tensor) -> torch.Tensor:
    mean, std = (torch.tensor(value, device=batch.device).view(1, 3, 1, 1) for value in (MEAN, STD))
    return (batch - mean) / std


def to_gpu(pixels: np.ndarray, rows: np.ndarray) -> torch.Tensor:
    batch = np.stack([pixels[row] for row in rows])
    return torch.from_numpy(batch).pin_memory().to(DEVICE, non_blocking=True).permute(0, 3, 1, 2).float() / 255


def resize(batch: torch.Tensor) -> torch.Tensor:
    return F.interpolate(batch, SIZE, mode="bilinear", antialias=True, align_corners=False)


def change(batch: torch.Tensor) -> torch.Tensor:
    """Random turns, crops, light and blur, done on the graphics card."""
    n, device = len(batch), batch.device
    rand = lambda low, high, *shape: torch.rand(n, *shape, device=device) * (high - low) + low
    angle, zoom = rand(-math.pi, math.pi) * (rand(0, 1) < 0.5) + rand(-0.35, 0.35), rand(0.45, 1.05)
    stretch, flip = rand(0.8, 1.25).sqrt(), (rand(0, 1) < 0.5).float() * 2 - 1
    room = (1 - zoom).clamp(min=0)
    turn = torch.stack([
        torch.stack([torch.cos(angle) * zoom * stretch * flip, -torch.sin(angle) * zoom / stretch, rand(-1, 1) * room], 1),
        torch.stack([torch.sin(angle) * zoom * stretch * flip, torch.cos(angle) * zoom / stretch, rand(-1, 1) * room], 1)], 1)
    batch = F.grid_sample(batch, F.affine_grid(turn, (n, 3, SIZE, SIZE), align_corners=False), mode="bilinear",
                          padding_mode="reflection", align_corners=False)

    one = lambda low, high: rand(low, high, 1, 1, 1)
    batch = batch * one(0.6, 1.4) * rand(0.88, 1.12, 3, 1, 1)
    grey = batch.mean((1, 2, 3), keepdim=True)
    batch = (batch - grey) * one(0.6, 1.4) + grey
    plain = (batch * torch.tensor([0.299, 0.587, 0.114], device=device).view(1, 3, 1, 1)).sum(1, keepdim=True)
    batch = plain + (batch - plain) * one(0.6, 1.4)

    soft = rand(0, 1) < 0.25                                   # out of focus or a small web picture
    if soft.any():
        small = F.interpolate(batch[soft], random.choice((72, 96, 128)), mode="bilinear", antialias=True, align_corners=False)
        batch[soft] = F.interpolate(small, SIZE, mode="bilinear", align_corners=False)
    batch = batch + torch.randn_like(batch) * one(0, 0.04)
    for number in (rand(0, 1) < 0.25).nonzero().flatten().tolist():  # something covers a part
        high, wide = random.randint(20, 80), random.randint(20, 80)
        top, left = random.randint(0, SIZE - high), random.randint(0, SIZE - wide)
        batch[number, :, top:top + high, left:left + wide] = torch.rand(3, 1, 1, device=device)
    return batch.clamp(0, 1)


@torch.no_grad()
def answers(model: nn.Module, pixels: np.ndarray, rows: np.ndarray) -> torch.Tensor:
    model.eval()
    found = []
    for start in range(0, len(rows), 128):
        with torch.autocast(DEVICE):
            found.append(model(normalise(resize(to_gpu(pixels, rows[start:start + 128])))).float().cpu())
    return torch.cat(found)


def main() -> None:
    options = argparse.ArgumentParser()
    options.add_argument("--name", default="final")
    options.add_argument("--epochs", type=int, default=14)
    options.add_argument("--batch", type=int, default=64)
    options.add_argument("--field", type=float, default=0.65, help="share of field photos in training, where a class has some")
    options.add_argument("--rate", type=float, default=6e-4)
    options.add_argument("--steps", type=int, default=0, help="stop early, for a quick test")
    chosen = options.parse_args()
    random.seed(42), np.random.seed(42), torch.manual_seed(42)

    photos = json.loads((WORK / "photos.json").read_text(encoding="utf-8"))
    pixels = np.load(WORK / "pixels.npy", mmap_mode="r")
    names = sorted({photo["label"] for photo in photos})
    code = {name: number for number, name in enumerate(names)}
    pick = lambda part: [photo for photo in photos if photo["part"] == part]
    rows_of = lambda some: np.array([photo["row"] for photo in some])
    codes_of = lambda some: np.array([code[photo["label"]] for photo in some])

    train = pick("train")
    rows, codes = rows_of(train), codes_of(train)
    field = np.array([photo["source"] == "doc" for photo in train])
    chance = np.zeros(len(train))
    for number in range(len(names)):   # each class equally often
        lab, out = (codes == number) & ~field, (codes == number) & field
        share = min(chosen.field, out.sum() * 6 / 300)          # few field photos are not repeated too often
        chance[lab] = (1 - share) / lab.sum()
        if out.any():
            chance[out] = share / out.sum()
    chance /= chance.sum()

    checks = {part: pick(part) for part in ("val", "field_val")}
    model = build(len(names)).to(DEVICE)
    smooth = torch.optim.swa_utils.AveragedModel(model, multi_avg_fn=torch.optim.swa_utils.get_ema_multi_avg_fn(0.998), use_buffers=True)
    head = list(model.classifier.parameters())
    body = [value for name, value in model.named_parameters() if not name.startswith("classifier")]
    steps_each = min(len(train), 15_000) // chosen.batch
    steps = chosen.steps or steps_each * chosen.epochs
    best_rates = [chosen.rate / 3, chosen.rate * 3]
    optimizer = torch.optim.AdamW([{"params": body}, {"params": head}], lr=chosen.rate, weight_decay=0.02)
    plan = torch.optim.lr_scheduler.OneCycleLR(optimizer, best_rates, total_steps=steps, pct_start=0.15)
    scaler = torch.amp.GradScaler(DEVICE)
    loss_of = nn.CrossEntropyLoss(label_smoothing=0.1)

    best, history, started, running = 0.0, [], time.time(), 0.0
    order = np.random.default_rng(42)
    for step in range(1, steps + 1):
        model.train()
        some = order.choice(len(train), chosen.batch, p=chance)
        batch, right = normalise(change(to_gpu(pixels, rows[some]))), torch.from_numpy(codes[some]).to(DEVICE)
        with torch.autocast(DEVICE):
            loss = loss_of(model(batch), right)
        optimizer.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.unscale_(optimizer)
        nn.utils.clip_grad_norm_(model.parameters(), 2.0)
        scaler.step(optimizer)
        scaler.update()
        plan.step()
        smooth.update_parameters(model)
        running += loss.item()
        if step % steps_each == 0 or step == steps:
            score = {}
            for part, some_photos in checks.items():
                guess = answers(smooth.module, pixels, rows_of(some_photos)).argmax(1).numpy()
                real = codes_of(some_photos)
                score[part] = float(f1_score(real, guess, average="macro", labels=np.unique(real), zero_division=0))
            total = (score["val"] + score["field_val"]) / 2
            history.append({"epoch": math.ceil(step / steps_each), "loss": round(running / steps_each, 4), **{k: round(v, 4) for k, v in score.items()}})
            running = 0.0
            mark = ""
            if total > best:
                best, mark = total, " saved"
                torch.save(smooth.module.state_dict(), WORK / f"{chosen.name}.pt")
            print(history[-1], f"{time.time() - started:.0f}s{mark}", flush=True)
    (WORK / f"{chosen.name}.json").write_text(json.dumps(
        {"classes": names, "settings": vars(chosen), "history": history, "best": round(best, 4),
         "minutes": round((time.time() - started) / 60, 1)}, indent=1), encoding="utf-8")
    print("GPU memory", round(torch.cuda.max_memory_allocated() / 2**30, 1), "GB")


if __name__ == "__main__":
    main()
