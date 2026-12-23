#!/usr/bin/env python3
"""Контрольные вопросы: находит ли поиск нужную статью. Запуск: python scripts/eval_search.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from aiteke.search import Index  # noqa: E402

# (вопрос, язык, закон, допустимые статьи)
CASES = [
    ("Меня уволили без объяснения причин, как оспорить?", "ru", "trudovoy", "160 52 53"),
    ("Задерживают зарплату два месяца", "ru", "trudovoy", "113"),
    ("Сколько дней отпуска положено в год", "ru", "trudovoy", "88"),
    ("Какой испытательный срок при приеме на работу", "ru", "trudovoy", "36"),
    ("Можно ли увольнять беременную", "ru", "trudovoy", "54"),
    ("Заставляют работать сверхурочно, как оплачивается", "ru", "trudovoy", "108 77"),
    ("Что грозит за кражу телефона", "ru", "ugolka", "188"),
    ("Меня обманули мошенники и забрали деньги", "ru", "ugolka", "190"),
    ("Что будет за вождение в пьяном виде", "ru", "adm", "608"),
    ("Оскорбили в интернете, что можно сделать", "ru", "adm", "73-3"),
    ("Какие права у задержанного", "ru", "upk", "131 64"),
    ("Сколько платить алименты на двоих детей", "ru", "semya", "139"),
    ("Как развестись через суд", "ru", "semya", "18 19 20 21"),
    ("Вернуть некачественный товар в магазин", "ru", "potrebiteli", "15 14 30 16"),
    ("В какой срок нужно принять наследство", "ru", "gk", "1072-2 1072"),
    ("Какой срок исковой давности", "ru", "gk", "178"),
    ("Арендодатель не возвращает залог за квартиру", "ru", "gk", "303 304 540 556"),
    ("Жалақы кешіктірілді", "kz", "trudovoy", "113"),
    ("Мені жұмыстан шығарды, қалай шағымданамын", "kz", "trudovoy", "160 52 53"),
    ("Ұрлық үшін қандай жаза", "kz", "ugolka", "188"),
    ("Алимент мөлшері қандай", "kz", "semya", "139"),
    ("Еңбек демалысы неше күн", "kz", "trudovoy", "88"),
    ("Алаяқтар ақшамды алып кетті", "kz", "ugolka", "190"),
    ("Мас күйінде көлік жүргізу", "kz", "adm", "608"),
]


def run(ix, search=None):
    search = search or (lambda q, lang: ix.smart_search(q, lang))
    top1 = hit = 0
    misses = []
    for q, lang, base, arts in CASES:
        res = search(q, lang)
        ok = [r["law_id"].startswith(base) and r["article"] in arts.split() for r in res]
        hit += any(ok)
        top1 += bool(ok and ok[0])
        if not any(ok):
            misses.append((q, [(r["law_id"], r["article"]) for r in res[:4]]))
    return hit, top1, misses


if __name__ == "__main__":
    ix = Index.load(os.path.join(os.path.dirname(__file__), "..", "data", "index.json.gz"))
    hit, top1, misses = run(ix)
    print(f"Нужная статья найдена: {hit}/{len(CASES)}, стоит первой: {top1}/{len(CASES)}")
    for m in misses:
        print("  мимо:", m)
