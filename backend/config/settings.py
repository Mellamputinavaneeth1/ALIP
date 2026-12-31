"""Reads and checks all required settings once, when the app starts."""

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
MIN_SECRET_LENGTH = 32
ALLOWED_ALGORITHMS = ("HS256", "HS384", "HS512")
DEFAULT_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"

load_dotenv(BACKEND_DIR / ".env")


class SettingsError(RuntimeError):
    """Raised when backend/.env is missing or has invalid values."""


@dataclass(frozen=True)
class Settings:
    storage_mode: str
    mongodb_url: str
    database_name: str
    secret_key: str
    algorithm: str
    access_token_expire_minutes: int
    local_data_dir: Path
    allowed_origins: tuple[str, ...]
    demo_data: bool = False
    client_ip_header: str = ""

    @property
    def uses_local_storage(self) -> bool:
        return self.storage_mode == "local"

    @property
    def is_online(self) -> bool:
        """True once a website outside this computer may call the API."""
        return any(urlsplit(origin).hostname not in ("localhost", "127.0.0.1") for origin in self.allowed_origins)


def load_settings(env=os.environ) -> Settings:
    def get(name: str, default: str = "") -> str:
        return (env.get(name) or default).strip()

    problems = []

    storage_mode = get("STORAGE_MODE", "mongo").lower()
    if storage_mode not in ("mongo", "local"):
        problems.append("STORAGE_MODE must be 'mongo' or 'local'")
    if storage_mode == "mongo":
        for name in ("MONGODB_URL", "DATABASE_NAME"):
            if not get(name):
                problems.append(f"{name} is missing (or set STORAGE_MODE=local for development)")

    demo_data = get("DEMO_DATA").lower() == "true"
    if demo_data and storage_mode != "local":
        problems.append("DEMO_DATA works only with STORAGE_MODE=local, so sample data never mixes with real data")

    if len(get("SECRET_KEY")) < MIN_SECRET_LENGTH:
        problems.append(f"SECRET_KEY must have at least {MIN_SECRET_LENGTH} characters")

    minutes = get("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    if not minutes.isdigit() or int(minutes) == 0:
        problems.append("ACCESS_TOKEN_EXPIRE_MINUTES must be a whole number above 0")

    algorithm = get("ALGORITHM", "HS256")
    if algorithm not in ALLOWED_ALGORITHMS:
        problems.append(f"ALGORITHM must be one of {', '.join(ALLOWED_ALGORITHMS)}")

    origins = tuple(
        origin.strip().rstrip("/")
        for origin in get("ALLOWED_ORIGINS", DEFAULT_ORIGINS).split(",")
        if origin.strip()
    )
    if not all(origin.startswith(("http://", "https://")) for origin in origins):
        problems.append("ALLOWED_ORIGINS must be full addresses such as https://example.com, separated by commas")

    if problems:
        raise SettingsError(
            "ALIP cannot start. Fix these in backend/.env (see .env.example):\n  - "
            + "\n  - ".join(problems)
        )

    return Settings(
        storage_mode=storage_mode,
        mongodb_url=get("MONGODB_URL"),
        database_name=get("DATABASE_NAME"),
        secret_key=get("SECRET_KEY"),
        algorithm=algorithm,
        access_token_expire_minutes=int(minutes),
        local_data_dir=Path(get("LOCAL_DATA_DIR") or BACKEND_DIR / "data"),
        allowed_origins=origins,
        demo_data=demo_data,
        client_ip_header=get("CLIENT_IP_HEADER"),
    )


settings = load_settings()
