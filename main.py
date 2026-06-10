"""Site Watcher – мониторинг изменений на страницах с LLM-описанием.

    python main.py add https://example.com/pricing --name "Цены конкурента"
    python main.py list
    python main.py remove https://example.com/pricing
    python main.py check          # проверить все, уведомить об изменениях
    python main.py check --quiet  # для cron: вывод только при изменениях
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("main")

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from watcher import storage
from watcher.fetcher import fetch_text
from watcher.differ import make_diff, describe_changes
from watcher.notify import notify


def cmd_add(args) -> int:
    items = storage.load_watched()
    if any(w["url"] == args.url for w in items):
        print("Уже отслеживается")
        return 1
    text = fetch_text(args.url, args.hint)
    storage.write_snapshot(args.url, text)
    items.append({
        "url": args.url,
        "name": args.name or args.url,
        "hint": args.hint,
        "added": storage.now_str(),
        "last_change": "",
    })
    storage.save_watched(items)
    print(f"✅ Добавлено: {args.name or args.url} ({len(text)} символов текста)")
    return 0


def cmd_remove(args) -> int:
    items = storage.load_watched()
    kept = [w for w in items if w["url"] != args.url]
    if len(kept) == len(items):
        print("Такого URL нет в списке")
        return 1
    storage.save_watched(kept)
    print("Удалено")
    return 0


def cmd_list(_args) -> int:
    items = storage.load_watched()
    if not items:
        print("Список пуст – python main.py add <url>")
        return 0
    for w in items:
        change = f" · последнее изменение: {w['last_change']}" if w["last_change"] else ""
        print(f"• {w['name']}\n  {w['url']}{change}")
    return 0


def cmd_check(args) -> int:
    items = storage.load_watched()
    if not items:
        print("Список пуст")
        return 0

    groq_key = os.getenv("GROQ_API_KEY", "")
    gemini_key = os.getenv("GEMINI_API_KEY", "")
    tg_token = os.getenv("TELEGRAM_TOKEN", "")
    tg_chat = os.getenv("TELEGRAM_CHAT_ID", "")

    changed_count = 0
    for w in items:
        try:
            new_text = fetch_text(w["url"], w.get("hint", ""))
        except Exception as exc:
            log.error("%s: не удалось скачать (%s)", w["name"], exc)
            continue

        old_text = storage.read_snapshot(w["url"])
        if old_text is None:
            storage.write_snapshot(w["url"], new_text)
            continue

        if storage.text_hash(old_text) == storage.text_hash(new_text):
            if not args.quiet:
                print(f"= {w['name']}: без изменений")
            continue

        diff = make_diff(old_text, new_text)
        summary = describe_changes(w["name"], w["url"], diff,
                                   groq_key=groq_key, gemini_key=gemini_key)
        storage.write_snapshot(w["url"], new_text)

        if summary is None:
            if not args.quiet:
                print(f"~ {w['name']}: изменения – шум (счётчики/даты), пропускаю")
            continue

        w["last_change"] = storage.now_str()
        changed_count += 1
        notify(
            f"🔭 <b>{w['name']}</b> изменилась\n\n{summary}\n\n{w['url']}",
            token=tg_token, chat_id=tg_chat,
        )

    storage.save_watched(items)
    if not args.quiet:
        print(f"\nГотово: {changed_count} страниц с содержательными изменениями")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Site Watcher")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("add", help="добавить страницу")
    p.add_argument("url")
    p.add_argument("--name", default="")
    p.add_argument("--hint", default="",
                   help="подстрока HTML – следить только за частью страницы после неё")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("remove", help="убрать страницу")
    p.add_argument("url")
    p.set_defaults(func=cmd_remove)

    p = sub.add_parser("list", help="список наблюдаемых")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("check", help="проверить все страницы")
    p.add_argument("--quiet", action="store_true")
    p.set_defaults(func=cmd_check)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
