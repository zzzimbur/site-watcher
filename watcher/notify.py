"""Уведомления в Telegram (или консоль, если токена нет)."""

from __future__ import annotations

import logging

import httpx

log = logging.getLogger(__name__)


def notify(text: str, token: str = "", chat_id: str = "") -> None:
    if not token or not chat_id:
        print(text)
        return
    r = httpx.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text, "parse_mode": "HTML",
              "disable_web_page_preview": True},
        timeout=30,
    )
    r.raise_for_status()
