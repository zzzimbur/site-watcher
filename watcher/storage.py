"""Список наблюдаемых страниц + снапшоты текста."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

DATA_DIR = Path("data")
WATCHED_FILE = DATA_DIR / "watched.json"
SNAP_DIR = DATA_DIR / "snapshots"


def _slug(url: str) -> str:
    return hashlib.md5(url.encode()).hexdigest()[:12]


def load_watched() -> list[dict]:
    if WATCHED_FILE.exists():
        return json.loads(WATCHED_FILE.read_text(encoding="utf-8"))
    return []


def save_watched(items: list[dict]) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    WATCHED_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")


def snapshot_path(url: str) -> Path:
    SNAP_DIR.mkdir(parents=True, exist_ok=True)
    return SNAP_DIR / f"{_slug(url)}.txt"


def read_snapshot(url: str) -> str | None:
    p = snapshot_path(url)
    return p.read_text(encoding="utf-8") if p.exists() else None


def write_snapshot(url: str, text: str) -> None:
    snapshot_path(url).write_text(text, encoding="utf-8")


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")
