#!/usr/bin/env python3
"""Скачивает закон по ссылке и кладёт в laws/ под нужным именем.

  python scripts/fetch_law.py <URL-файла> <имя_без_расширения>
  пример: python scripts/fetch_law.py https://example/doc.pdf ugolka_rus

Скрипт проверяет, что скачался настоящий документ, а не страница-заглушка.
Работает с прямыми ссылками на PDF/DOCX/TXT. Если сайт отдаёт только веб-страницу
(adilet.zan.kz без JavaScript), скачай файл в браузере кнопкой «Скачать» и положи в laws/ вручную.
"""
import os
import sys

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    url, name = sys.argv[1], sys.argv[2]
    r = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0 (Aiteke law fetcher)"})
    r.raise_for_status()
    b = r.content
    if b[:4] == b"%PDF":
        ext = ".pdf"
    elif b[:2] == b"PK":
        ext = ".docx"
    elif b"<html" in b[:2000].lower():
        print("✗ Вместо документа пришла веб-страница. Скачай файл в браузере и положи в laws/ вручную.")
        return 1
    else:
        ext = ".txt"
    if len(b) < 20_000:
        print(f"✗ Файл подозрительно маленький ({len(b)} байт) — похоже, это не весь кодекс.")
        return 1
    out = os.path.join(ROOT, "laws", name + ext)
    with open(out, "wb") as f:
        f.write(b)
    print(f"✓ Сохранено: {out} ({len(b)//1024} КБ). Теперь: python scripts/build_index.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
