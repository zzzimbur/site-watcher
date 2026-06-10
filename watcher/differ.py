"""Diff двух снапшотов + LLM-описание изменений по-человечески."""

from __future__ import annotations

import difflib
import logging

import httpx

log = logging.getLogger(__name__)

PROMPT = (
    "Я слежу за изменениями на странице «{name}» ({url}).\n"
    "Вот diff текста страницы (строки с «-» удалены, с «+» добавлены):\n\n"
    "{diff}\n\n"
    "Опиши по-русски в 1–3 коротких предложениях, что содержательно изменилось.\n"
    "Игнорируй счётчики, даты, время, рекламу и технический шум.\n"
    "Если все изменения – шум, ответь ровно: ШУМ"
)


def make_diff(old: str, new: str, context: int = 1) -> str:
    diff_lines = list(difflib.unified_diff(
        old.splitlines(), new.splitlines(),
        lineterm="", n=context,
    ))[2:]  # без заголовков --- / +++
    return "\n".join(diff_lines[:120])  # ограничиваем размер для LLM


def describe_changes(name: str, url: str, diff: str,
                     groq_key: str = "", gemini_key: str = "") -> str | None:
    """Описание изменений. None – если LLM посчитал их шумом."""
    prompt = PROMPT.format(name=name, url=url, diff=diff)

    raw = None
    if groq_key:
        try:
            r = httpx.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {groq_key}"},
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                    "max_tokens": 300,
                },
                timeout=60,
            )
            r.raise_for_status()
            raw = r.json()["choices"][0]["message"]["content"].strip()
        except Exception as exc:
            log.warning("Groq не ответил (%s), пробую Gemini", exc)

    if raw is None and gemini_key:
        r = httpx.post(
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-2.0-flash:generateContent?key={gemini_key}",
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 300},
            },
            timeout=60,
        )
        r.raise_for_status()
        raw = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

    if raw is None:
        return "(LLM недоступен – изменения есть, см. diff)"
    if raw.upper().startswith("ШУМ"):
        return None
    return raw
