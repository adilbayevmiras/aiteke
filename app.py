"""Айтеке — ИИ-юрист Казахстана. Flask-приложение."""
import base64
import json
import logging
import os
import re

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, request, send_from_directory, stream_with_context

load_dotenv()

from aiteke import __version__, llm, prompts, security  # noqa: E402
from aiteke.scenarios import SCENARIOS  # noqa: E402
from aiteke.search import Index  # noqa: E402
from aiteke.textutil import clean_response  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
INDEX_PATH = os.environ.get("AITEKE_INDEX", os.path.join(ROOT, "data", "index.json.gz"))
FACTS = json.load(open(os.path.join(ROOT, "data", "facts.json"), encoding="utf-8"))

app = Flask(__name__, static_folder="static", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024

INDEX = Index.load(INDEX_PATH)

log = logging.getLogger("aiteke")

# Три уровня: на человека в минуту, на всех в минуту и на всех в сутки (чтобы никто не выжег ключ модели).
LIMITER = security.RateLimiter()
LIMIT = int(os.environ.get("RATE_LIMIT", "12"))
GLOBAL_LIMIT = int(os.environ.get("GLOBAL_RATE_LIMIT", "60"))
DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", "1500"))
FIND_LIMIT = 40


def limited():
    ip = security.client_ip(request)
    return not (LIMITER.allow("ip:" + ip, LIMIT, 60)
                and LIMITER.allow("all", GLOBAL_LIMIT, 60)
                and LIMITER.allow("day", DAILY_LIMIT, 86400))


def body():
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) else {}


def text_of(value, limit):
    return value.strip()[:limit] if isinstance(value, str) else ""


def err(msg, code=400):
    return jsonify({"error": msg}), code


def lang_of(v):
    return "kz" if v == "kz" else "ru"


def facts_for(text):
    low = text.lower()
    return [f["text"] for f in FACTS["items"] if any(k in low for k in f["keys"])]


def public_sources(src):
    return [{"n": i, "law": s["law"], "article": s["article"], "title": s["title"], "text": s["text"][:3700], "lang": s["lang"]}
            for i, s in enumerate(src, 1)]


def clean_history(h):
    out = []
    for m in (h if isinstance(h, list) else [])[-6:]:
        if isinstance(m, dict) and isinstance(m.get("role"), str) and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
            out.append({"role": m["role"], "content": security.mask_pii(m["content"][:1200])[0]})
    return out


def retrieve(query, lang, k=6, max_chars=7000):
    terms = llm.search_terms(query, prompts.REWRITE.format(lang="қазақша" if lang == "kz" else "русский"))
    return INDEX.smart_search(query, lang, terms, k=k, max_chars=max_chars)


def check_refs(answer, sources, lang):
    """Предупреждение, если модель назвала статью, которой ей не давали."""
    bad = INDEX.unverified_refs(answer, sources)
    return prompts.unverified_note(bad, lang) if bad else ""


def build_messages(lang, fmt, question, sources, history=None, extra=""):
    ctx = prompts.sources_block(sources, facts_for(question + " " + extra), lang)
    sysmsg = prompts.system(lang, fmt)
    msgs = [{"role": "system", "content": sysmsg}] + (history or [])
    head = "Дереккөздер" if lang == "kz" else "Источники"
    msgs.append({"role": "user", "content": f"{head}:\n{ctx}\n\n{extra}{question}\n\n{prompts.LANG_RULE[lang]}"})
    return msgs


_FOLLOW = re.compile(r"^(а|и|но|ну|тогда|значит|то есть|а если|а что|а как|а какой|а сколько|это|эт[оу]т?|этом|так|он|она|они|его|её|их|там|тут|сонда|ал|ал егер|бұл|ол|олар|және)\b|\b(в этом случае|в таком случае|об этом|по этому|этого|этой)\b", re.I)


def is_followup(question, history):
    """Уточнение к прошлому вопросу или новая тема? Новая тема не должна тащить за собой историю."""
    if not any(m["role"] == "user" for m in (history or [])):
        return False
    return bool(_FOLLOW.search(question.strip())) or len(question.split()) <= 2 and question.strip().endswith("?")


def retrieval_query(question, history):
    prev = [m["content"] for m in (history or []) if m["role"] == "user"]
    if prev and is_followup(question, history):
        return prev[-1][:300] + " " + question
    return question


def cited_numbers(text):
    return sorted({int(n) for m in re.finditer(r"\[(?:Источник|Дереккөз)[^\]]*\]", text) for n in re.findall(r"\d+", m.group(0))})


def pick_cited(src, text):
    """Показываем только те нормы, на которые модель реально сослалась (если сослалась)."""
    cited = set(cited_numbers(text))
    return [x for i, x in enumerate(src, 1) if i in cited] or src


def model_message(e, lang):
    """Подробности от провайдера пишем в лог сервера, посетителю — только понятный текст."""
    log.warning("LLM %s: %s", e.status, e)
    if e.status == 429:
        return "Модель перегружена, попробуй через минуту." if lang == "ru" else "Модель бос емес, бір минуттан соң көріңіз."
    if e.status == 500:
        return str(e)  # не задан ключ: сообщение для владельца сайта
    return "Модель сейчас не отвечает. Попробуй ещё раз." if lang == "ru" else "Модель қазір жауап бермей тұр. Қайта көріңіз."


def model_error(e, lang):
    return err(model_message(e, lang), e.status)


def guard(lang):
    """Общие проверки; возвращает (response|None)."""
    if limited():
        return err("Слишком много запросов. Подожди минуту." if lang == "ru" else "Сұраныс тым көп. Бір минут күтіңіз.", 429)
    if INDEX.empty:
        return jsonify({"answer": prompts.EMPTY_INDEX[lang], "sources": [], "lang": lang, "empty_index": True})
    return None


# ---------- чат ----------
def _chat_prepare():
    d = body()
    q = security.mask_pii(text_of(d.get("question"), 2000))[0]
    lang = lang_of(d.get("lang"))
    history = clean_history(d.get("history"))
    if not is_followup(q, history):
        history = []
    return q, lang, history


@app.post("/api/ask")
@app.post("/ask")
def ask():
    q, lang, history = _chat_prepare()
    if not q:
        return err("Вопрос пустой")
    g = guard(lang)
    if g:
        return g
    src = retrieve(retrieval_query(q, history), lang)
    if not src:
        return jsonify({"answer": prompts.NO_BASE[lang] + "\n\n" + prompts.DISCLAIMER[lang], "sources": [], "lang": lang})
    try:
        ans = llm.chat(build_messages(lang, prompts.CHAT_FORMAT[lang], q, src, history), max_tokens=900)
    except llm.LLMError as e:
        return model_error(e, lang)
    note = check_refs(ans, src, lang)
    if note:
        ans += "\n\n" + note
    return jsonify({"answer": ans + "\n\n_" + prompts.DISCLAIMER[lang] + "_", "sources": public_sources(src), "cited": cited_numbers(ans), "lang": lang})


@app.post("/api/ask/stream")
def ask_stream():
    q, lang, history = _chat_prepare()
    if not q:
        return err("Вопрос пустой")
    g = guard(lang)
    if g:
        return g
    src = retrieve(retrieval_query(q, history), lang)

    def gen():
        def ev(o):
            return json.dumps(o, ensure_ascii=False) + "\n"
        if not src:
            yield ev({"type": "delta", "text": prompts.NO_BASE[lang]})
            yield ev({"type": "done", "disclaimer": prompts.DISCLAIMER[lang]})
            return
        yield ev({"type": "sources", "sources": public_sources(src)})
        full = ""
        try:
            for piece in llm.chat_stream(build_messages(lang, prompts.CHAT_FORMAT[lang], q, src, history), max_tokens=900):
                full += piece
                yield ev({"type": "delta", "text": piece})
        except llm.LLMError as e:
            yield ev({"type": "error", "message": model_message(e, lang)})
            return
        yield ev({"type": "done", "disclaimer": prompts.DISCLAIMER[lang], "cited": cited_numbers(full), "warning": check_refs(full, src, lang)})

    return Response(stream_with_context(gen()), mimetype="application/x-ndjson", headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"})


# ---------- Оракул ----------
@app.post("/api/oracle")
@app.post("/oracle")
def oracle():
    d = body()
    s, hidden = security.mask_pii(text_of(d.get("situation"), 3500))
    lang = lang_of(d.get("lang"))
    prev = security.mask_pii(text_of(d.get("prev_analysis"), 2500))[0]
    if not s:
        return err("Опишите ситуацию")
    g = guard(lang)
    if g:
        return g
    src = retrieve(s[:600], lang, k=7)
    if not src:
        return jsonify({"analysis": prompts.NO_BASE[lang] + "\n\n_" + prompts.DISCLAIMER[lang] + "_", "sources": [], "lang": lang})
    extra = ""
    if prev:
        extra = ("Предыдущий анализ (пользователь дополнил ситуацию, обнови выводы):\n" if lang == "ru" else "Алдыңғы талдау (пайдаланушы жағдайды толықтырды, қорытындыны жаңарт):\n") + prev + "\n\n" + ("Ситуация: " if lang == "ru" else "Жағдай: ")
    try:
        ans = llm.chat(build_messages(lang, prompts.ORACLE_FORMAT[lang], s, src, extra=extra), max_tokens=1300)
    except llm.LLMError as e:
        return model_error(e, lang)
    note = check_refs(ans, src, lang)
    if note:
        ans += "\n\n" + note
    return jsonify({"analysis": ans + "\n\n_" + prompts.DISCLAIMER[lang] + "_", "sources": public_sources(src), "lang": lang, "masked": hidden})


# ---------- черновик заявления ----------
@app.post("/api/draft")
def draft():
    d = body()
    s, hidden = security.mask_pii(text_of(d.get("situation"), 2500))
    lang = lang_of(d.get("lang"))
    kind = d.get("kind") if d.get("kind") in prompts.DRAFT_KINDS else "other"
    if len(s) < 20:
        return err("Опиши ситуацию подробнее." if lang == "ru" else "Жағдайды толығырақ сипаттаңыз.")
    g = guard(lang)
    if g:
        return g
    title = prompts.DRAFT_KINDS[kind][lang]
    src = retrieve(f"{title}. {s[:600]}", lang, k=5, max_chars=6000)
    try:
        ans = llm.chat(build_messages(lang, prompts.DRAFT_FORMAT[lang].format(title=title), s, src), max_tokens=1300)
    except llm.LLMError as e:
        return model_error(e, lang)
    ans = re.sub(r"\s*\[(?:Источник|Дереккөз)[^\]]*\]", "", ans)
    return jsonify({"title": title, "draft": ans.replace("**", ""), "warning": check_refs(ans, src, lang), "sources": public_sources(src), "masked": hidden})


# ---------- Документы ----------
IMG = {"png", "jpg", "jpeg", "webp"}


@app.post("/api/analyze")
@app.post("/analyze-doc")
def analyze():
    lang = lang_of(request.form.get("lang"))
    focus = security.mask_pii(text_of(request.form.get("focus"), 500))[0]
    typed = text_of(request.form.get("text_input"), 9000)
    g = guard(lang)
    if g:
        return g
    f = request.files.get("file")
    text, image_url = typed, None
    if f and f.filename:
        ext = f.filename.rsplit(".", 1)[-1].lower()
        raw = f.read()
        try:
            if ext == "pdf":
                text = security.pdf_text(raw) + "\n" + typed
            elif ext == "docx":
                text = security.docx_text(raw) + "\n" + typed
            elif ext in ("txt", "md"):
                text = raw[:200_000].decode("utf-8", "ignore") + "\n" + typed
            elif ext in IMG:
                if len(raw) > 4 * 1024 * 1024:
                    return err("Фото больше 4 МБ — уменьши его или вставь текст.")
                mime = security.image_mime(raw)
                if not mime:
                    return err("Это не фото PNG, JPG или WEBP.")
                image_url = f"data:{mime};base64,{base64.b64encode(raw).decode()}"
            else:
                return err("Поддерживаются PDF, DOCX, TXT и фото (PNG/JPG/WEBP).")
        except security.BadFile as e:
            return err(str(e))
        except Exception:  # noqa: BLE001
            log.exception("Не удалось прочитать файл")
            return err("Не удалось прочитать файл. Возможно, он повреждён или защищён паролем.")
    text = text.strip()
    if not text and not image_url:
        return err("Загрузи файл или вставь текст документа.")

    if image_url and not text:
        try:
            q = "Дословно перепиши весь текст на изображении (документ из Казахстана). Только текст, без комментариев."
            text = llm.vision([{"role": "user", "content": [{"type": "text", "text": q}, {"type": "image_url", "image_url": {"url": image_url}}]}], max_tokens=1500)
        except llm.LLMError as e:
            return err("Не удалось распознать фото. " + model_message(e, lang), e.status)
        if not text.strip():
            return err("На фото не нашёл текста. Попробуй более чёткий снимок или вставь текст.")

    text, hidden = security.mask_pii(text[:9000])
    text = text.replace("<<<", "«").replace(">>>", "»")  # документ не должен «закрыть» свой блок
    src = INDEX.search((focus + " " + text[:700]).strip(), lang, k=6, max_chars=5000)
    extra = ("Фокус пользователя: " + focus + "\n\n" if focus else "") + ("Документ (данные для анализа):\n<<<\n" + text + "\n>>>\n\nЗадача: " if lang == "ru" else "Құжат (талдауға арналған дерек):\n<<<\n" + text + "\n>>>\n\nТапсырма: ")
    try:
        ans = llm.chat(build_messages(lang, prompts.DOC_FORMAT[lang], "Проанализируй документ." if lang == "ru" else "Құжатты талда.", src, extra=extra), max_tokens=1400)
    except llm.LLMError as e:
        return model_error(e, lang)
    return jsonify({"analysis": ans + "\n\n_" + prompts.DISCLAIMER[lang] + "_", "sources": public_sources(src), "lang": lang, "chars": len(text), "masked": hidden})


# ---------- справочник ----------
@app.get("/api/laws")
def laws():
    return jsonify({"laws": INDEX.catalog(), "total": len(INDEX.docs)})


@app.get("/api/article")
def article():
    law, n = request.args.get("law", "")[:80], request.args.get("n", "").strip()[:20]
    return jsonify({"results": INDEX.lookup(law, n)}) if law and n else err("Нужны law и n")


@app.get("/api/find")
def find():
    q = (request.args.get("q") or "").strip()[:300]
    lang = lang_of(request.args.get("lang"))
    if not q:
        return jsonify({"results": []})
    if not LIMITER.allow("find:" + security.client_ip(request), FIND_LIMIT, 60):
        return err("Слишком много запросов", 429)
    res = INDEX.search(q, lang, k=10, max_chars=20000)
    return jsonify({"results": [{**r, "text": r["text"][:1500]} for r in res]})


@app.get("/api/scenarios")
def scenarios():
    return jsonify({"items": SCENARIOS})


@app.get("/api/health")
@app.get("/health")
def health():
    c = llm.cfg()
    return jsonify({"status": "ok", "version": __version__, "laws": len(INDEX.laws), "fragments": len(INDEX.docs), "llm_configured": bool(c["key"]) or c["mock"], "model": c["model"]})


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.before_request
def reject_foreign():
    if request.method == "POST" and not security.same_origin(request):
        return err("Запрос с чужого сайта отклонён", 403)
    return None


@app.errorhandler(413)
def too_large(_e):
    return err("Файл больше 12 МБ.", 413)


@app.after_request
def headers(resp):
    return security.apply_headers(request, resp)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Айтеке v{__version__}: законов {len(INDEX.laws)}, фрагментов {len(INDEX.docs)} → http://localhost:{port}")
    # Локально слушаем только этот компьютер. Отладчик Flask не включаем: он позволяет выполнять код.
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=port)
