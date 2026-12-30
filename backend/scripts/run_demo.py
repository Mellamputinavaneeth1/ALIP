"""
Starts the backend with invented sample data, for presentations.

    python scripts/run_demo.py            keeps the data of the last demo
    python scripts/run_demo.py --reset    starts again with fresh data

The data is in backend/demo_data, never in your database or your normal local
files. The app shows a "Demo data" bar. If backend/.env has a weather key, the
weather is real; otherwise the weather page shows an error.
"""

import argparse
import asyncio
import os
import secrets
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
FOLDER = BACKEND / "demo_data"
ACCOUNTS = FOLDER / "DEMO_ACCOUNTS.txt"


def main() -> None:
    options = argparse.ArgumentParser(description="Start ALIP with sample data")
    options.add_argument("--reset", action="store_true", help="remove the old sample data first")
    options.add_argument("--port", type=int, default=8000)
    chosen = options.parse_args()

    # Set before the app is imported. These win over backend/.env.
    os.environ.update(STORAGE_MODE="local", DEMO_DATA="true", LOCAL_DATA_DIR=str(FOLDER), MONGODB_URL="",
                      SECRET_KEY=secrets.token_hex(32), ACCESS_TOKEN_EXPIRE_MINUTES="240")
    sys.path.insert(0, str(BACKEND))
    os.chdir(BACKEND)

    if chosen.reset:
        for file in (*FOLDER.glob("local_*.json"), ACCOUNTS):
            file.unlink(missing_ok=True)
    if not ACCOUNTS.exists():
        from scripts import demo_data
        if (FOLDER / "local_users.json").exists():
            sys.exit("The sample data is incomplete. Start again with --reset.")
        password = "demo-" + secrets.token_hex(4)
        FOLDER.mkdir(exist_ok=True)
        asyncio.run(demo_data.create(password))
        lines = [f"{demo_data.email(name):25} {person['role']:7} {person['full_name']}, {person['location']}"
                 for name, person in demo_data.PEOPLE.items()]
        ACCOUNTS.write_text("\n".join(["Sample accounts, only for the demo", "", *lines, "",
                                       f"Password for all of them: {password}", ""]), encoding="utf-8")
    print(f"\n{ACCOUNTS.read_text(encoding='utf-8')}\nListings expire after some days. Use --reset for fresh ones.\n", flush=True)

    import uvicorn
    uvicorn.run("main:app", port=chosen.port)


if __name__ == "__main__":
    main()
