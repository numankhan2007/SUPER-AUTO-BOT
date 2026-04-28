"""Configuration loader for SUPER-AUTO-BOT."""

import os
import yaml
from pathlib import Path
from typing import Any, cast

try:
    # Optional: environment loading from .env
    from dotenv import load_dotenv  # type: ignore

    # Load .env file (if present)
    load_dotenv()
except ModuleNotFoundError:
    # Keep running with plain environment variables.
    pass

# Project root directory
ROOT_DIR = Path(__file__).parent.parent
CONFIG_DIR = ROOT_DIR / "config"
DATA_DIR = ROOT_DIR / "data"

# Ensure data directory exists
DATA_DIR.mkdir(exist_ok=True)


def load_settings() -> dict[str, Any]:
    """Load settings from config/settings.yaml."""
    settings_file = CONFIG_DIR / "settings.yaml"
    if not settings_file.exists():
        return {}

    with open(settings_file, "r") as f:
        loaded = yaml.safe_load(f)

    if isinstance(loaded, dict):
        return cast(dict[str, Any], loaded)

    return {}


# ── Environment Variables ──
INSTAGRAM_USERNAME = os.getenv("INSTAGRAM_USERNAME", "")
INSTAGRAM_PASSWORD = os.getenv("INSTAGRAM_PASSWORD", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
BOT_USERNAME = os.getenv("BOT_USERNAME", "")
def _parse_target_threads(raw: str) -> list[int]:
    """Parse TARGET_THREADS env var into a list of thread IDs (ints)."""
    parts = [p.strip() for p in (raw or "").split(",")]
    ids: list[int] = []
    for p in parts:
        if not p:
            continue
        try:
            ids.append(int(p))
        except ValueError:
            # Skip invalid entries
            continue
    return ids


TARGET_THREADS = _parse_target_threads(os.getenv("TARGET_THREADS", ""))
PROXY_URL = os.getenv("PROXY_URL", None)

# ── Paths ──
SESSION_FILE = DATA_DIR / "session.json"
SEEN_MESSAGES_FILE = DATA_DIR / "seen_messages.json"
GROUP_MEMBERS_FILE = DATA_DIR / "group_members.json"

# ── Settings ──
SETTINGS = load_settings()
