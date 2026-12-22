#!/usr/bin/env python3
"""Собирает data/index.json.gz из файлов в папке laws/ (PDF, DOCX, TXT).

Запуск:  python scripts/build_index.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from aiteke import registry  # noqa: E402
from aiteke.ingest import read_any, to_chunks  # noqa: E402
from aiteke.search import Index  # noqa: E402

LAWS_DIR = os.path.join(ROOT, "laws")
OUT = os.path.join(ROOT, "data", "index.json.gz")
EXT = (".pdf", ".docx", ".txt")


def main():
    files = sorted(f for f in os.listdir(LAWS_DIR) if f.lower().endswith(EXT))
    if not files:
        print("В папке laws/ нет файлов. Положи туда PDF/DOCX/TXT кодексов (см. laws/README.md).")
        return 1
    batch = []
    for f in files:
        stem_name = os.path.splitext(f)[0]
        lid, base, lang = registry.identify(stem_name)
        name = registry.law_name(base, lang, registry.pretty_from_filename(f))
        if "obshaya" in stem_name:
            name += " (Общая часть)" if lang == "ru" else " (Жалпы бөлім)"
        elif "osobennaya" in stem_name:
            name += " (Особенная часть)" if lang == "ru" else " (Ерекше бөлім)"
        try:
            text = read_any(os.path.join(LAWS_DIR, f))
        except Exception as e:  # noqa: BLE001
            print(f"  ✗ {f}: не прочитался ({e})")
            continue
        chunks = to_chunks(text)
        if not chunks:
            print(f"  ✗ {f}: пустой текст (скан без текстового слоя?)")
            continue
        arts = len({c['article'] for c in chunks if c['article']})
        print(f"  ✓ {f:32s} {name}  [{lang}]  статей: {arts}, фрагментов: {len(chunks)}")
        batch.append(({"id": lid, "base": base, "name": name, "lang": lang, "file": f}, chunks))
    if not batch:
        return 1
    ix = Index.from_chunks(batch)
    ix.save(OUT)
    print(f"\nГотово: {OUT}  ({os.path.getsize(OUT)/1024:.0f} КБ, законов: {len(batch)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
