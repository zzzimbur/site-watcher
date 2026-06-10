"""Загрузка страницы и выжимка видимого текста из HTML."""

from __future__ import annotations

import html as html_mod
import re

import httpx

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
}


def fetch_text(url: str, css_hint: str = "") -> str:
    """Скачивает страницу и возвращает нормализованный текст.

    css_hint – необязательная подстрока: если задана, берём только часть HTML
    после её первого вхождения (грубое сужение зоны наблюдения без bs4).
    """
    with httpx.Client(headers=HEADERS, timeout=30, follow_redirects=True) as client:
        r = client.get(url)
        r.raise_for_status()
        html = r.text

    if css_hint:
        pos = html.find(css_hint)
        if pos != -1:
            html = html[pos:pos + 100_000]

    # выкидываем невидимое
    html = re.sub(r"<(script|style|noscript|svg|head)[^>]*>.*?</\1>", " ",
                  html, flags=re.S | re.I)
    html = re.sub(r"<!--.*?-->", " ", html, flags=re.S)
    # блочные теги – в переносы строк, чтобы diff был построчным
    html = re.sub(r"</?(p|div|li|tr|h[1-6]|br|section|article)[^>]*>", "\n", html, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", html)
    text = html_mod.unescape(text)

    lines = []
    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        if len(line) > 2:
            lines.append(line)
    return "\n".join(lines)
