"""
Measures how long the backend takes to answer, and saves every single value.

    python scripts/measure_performance.py

It starts its own server with sample data and stops it afterwards. Weather,
Gemini and disease detection are left out: the first two depend on outside
services, and the third has no trained model yet.
"""

import asyncio
import json
import multiprocessing
import os
import platform
import statistics
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
OUTPUT = BACKEND / "evaluation" / "response_times.json"
PORT = 8765
ADDRESS = f"http://127.0.0.1:{PORT}"
RUNS = 50
PASSWORD = "sample-only-password"

SOIL = {"nitrogen": 90, "phosphorous": 42, "potassium": 43, "temperature": 24, "humidity": 80, "ph": 6.5,
        "rainfall": 200, "season": "kharif"}
REQUESTS = [  # name, who, method, path, body
    ("Start page", None, "GET", "/", None),
    ("Login", None, "POST", "/auth/login", {"email": "broker@example.com", "password": PASSWORD}),
    ("Crop recommendation", "farmer", "POST", "/crop/recommend/manual", SOIL),
    ("Listing search", "broker", "GET", "/market/listings", None),
    ("Regional supply", "broker", "GET", "/market/supply/Guntur", None),
    ("Notifications", "broker", "GET", "/notifications", None),
    ("Shipments", "broker", "GET", "/market/shipments", None),
    ("Demand analysis", "broker", "GET", "/market/demand/analysis/Guntur/tomato/5000", None),
]


def serve(environment: dict) -> None:
    os.environ.update(environment)
    os.chdir(BACKEND)
    sys.path.insert(0, str(BACKEND))
    from scripts import demo_data
    asyncio.run(demo_data.create(PASSWORD))
    import uvicorn
    uvicorn.run("main:app", port=PORT, log_level="warning")


def measure() -> dict:
    import httpx
    with httpx.Client(base_url=ADDRESS, timeout=30) as client:
        started = time.monotonic()
        while True:
            try:
                client.get("/")
                break
            except httpx.TransportError:
                if time.monotonic() - started > 60:
                    sys.exit("The server did not start.")
                time.sleep(0.5)
        headers = {None: {}}
        for name in ("farmer", "broker"):
            reply = client.post("/auth/login", json={"email": f"{name}@example.com", "password": PASSWORD})
            headers[name] = {"Authorization": f"Bearer {reply.json()['access_token']}"}

        results = {}
        for name, who, method, path, body in REQUESTS:
            values = []
            for number in range(RUNS + 1):
                start = time.perf_counter()
                client.request(method, path, json=body, headers=headers[who]).raise_for_status()
                if number:  # the first request also loads things, so it does not count
                    values.append(round((time.perf_counter() - start) * 1000, 2))
            results[name] = {"path": path, "median_ms": round(statistics.median(values), 1),
                             "slowest_ms": max(values), "all_ms": values}
            print(f"{name:20} median {results[name]['median_ms']:8.1f} ms   slowest {max(values):8.1f} ms")
        return results


def main() -> None:
    environment = {
        "STORAGE_MODE": "local", "DEMO_DATA": "true", "LOCAL_DATA_DIR": tempfile.mkdtemp(prefix="alip-measure-"),
        "MONGODB_URL": "", "SECRET_KEY": "x" * 40, "WEATHER_API_KEY": "", "GEMINI_API_KEY": "",
    }
    server = multiprocessing.get_context("spawn").Process(target=serve, args=(environment,), daemon=True)
    server.start()
    try:
        results = measure()
    finally:
        server.terminate()
        server.join()
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps({
        "measured_at": datetime.now().isoformat(timespec="minutes"),
        "conditions": f"{RUNS} requests one after the other, server and client on the same computer, local files "
                      "instead of MongoDB, sample data, no internet services",
        "system": f"{platform.system()} {platform.release()}, Python {platform.python_version()}",
        "results": results,
    }, indent=1), encoding="utf-8")
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    main()
