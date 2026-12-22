"""Айтеке — ИИ-юрист Казахстана. Flask-приложение."""
import base64
import json
import os
import re
import time
from collections import defaultdict, deque

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, request, send_from_directory, stream_with_context

load_dotenv()

from aiteke import __version__, llm, prompts  # noqa: E402
from aiteke.ingest import read_docx, read_pdf  # noqa: E402
from aiteke.scenarios import SCENARIOS  # noqa: E402
from aiteke.search import Index  # noqa: E402
from aiteke.textutil import clean_response  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
INDEX_PATH = os.environ.get("AITEKE_INDEX", os.path.join(ROOT, "data", "index.json.gz"))
FACTS = json.load(open(os.path.join(ROOT, "data", "facts.json"), encoding="utf-8"))

app = Flask(__name__, static_folder="static", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024

INDEX = Index.load(INDEX_PATH)

# ---------- простой лимитер (на процесс) ----------
_HITS = defaultdict(deque)
LIMIT, WINDOW = int(os.environ.get("RATE_LIMIT", "20")), 60


def limited():
    ip = (request.headers.get("X-Forwarded-For", request.remote_addr) or "?").split(",")[0].strip()
    q, now = _HITS[ip], time.time()
    while q and now - q[0] > WINDOW:
        q.popleft()
    if len(q) >= LIMIT:
        return True
    q.append(now)
    return False


def err(msg, code=400):
    return jsonify({"error": msg}), code


def lang_of(v):
    return "kz" if v == "kz" else "ru"


def facts_for(text):
    low = text.lower()
    return [f["text"] for f in FACTS["items"] if any(k in low for k in f["keys"])]


def public_sources(src):
    return [{"n": i, "law": s["law"], "article": s["article"], "title": s["title"], "text": s["text"][:1500], "lang": s["lang"]}
            for i, s in enumerate(src, 1)]


def clean_history(h):
    out = []
    for m in (h or [])[-6:]:
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
            out.append({"role": m["role"], "content": m["content"][:1200]})
    return out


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


def guard(lang):
    """Общие проверки; возвращает (response|None)."""
    if limited():
        return err("Слишком много запросов. Подожди минуту." if lang == "ru" else "Сұраныс тым көп. Бір минут күтіңіз.", 429)
    if INDEX.empty:
        return jsonify({"answer": prompts.EMPTY_INDEX[lang], "sources": [], "lang": lang, "empty_index": True})
    return None


# ---------- чат ----------
def _chat_prepare():
    d = request.get_json(silent=True) or {}
    q = (d.get("question") or "").strip()[:2000]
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
    src = INDEX.search(retrieval_query(q, history), lang, k=6, max_chars=5500)
    if not src:
        return jsonify({"answer": prompts.NO_BASE[lang] + "\n\n" + prompts.DISCLAIMER[lang], "sources": [], "lang": lang})
    try:
        ans = llm.chat(build_messages(lang, prompts.CHAT_FORMAT[lang], q, src, history), max_tokens=900)
    except llm.LLMError as e:
        return err(str(e), e.status)
    return jsonify({"answer": ans + "\n\n_" + prompts.DISCLAIMER[lang] + "_", "sources": public_sources(src), "cited": cited_numbers(ans), "lang": lang})


@app.post("/api/ask/stream")
def ask_stream():
    q, lang, history = _chat_prepare()
    if not q:
        return err("Вопрос пустой")
    g = guard(lang)
    if g:
        return g
    src = INDEX.search(retrieval_query(q, history), lang, k=6, max_chars=5500)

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
            yield ev({"type": "error", "message": str(e)})
            return
        yield ev({"type": "done", "disclaimer": prompts.DISCLAIMER[lang], "cited": cited_numbers(full)})

    return Response(stream_with_context(gen()), mimetype="application/x-ndjson", headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"})


# ---------- Оракул ----------
@app.post("/api/oracle")
@app.post("/oracle")
def oracle():
    d = request.get_json(silent=True) or {}
    s = (d.get("situation") or "").strip()[:3500]
    lang = lang_of(d.get("lang"))
    prev = (d.get("prev_analysis") or "").strip()[:2500]
    if not s:
        return err("Опишите ситуацию")
    g = guard(lang)
    if g:
        return g
    src = INDEX.search(s[:600], lang, k=7, max_chars=6000)
    if not src:
        return jsonify({"analysis": prompts.NO_BASE[lang] + "\n\n_" + prompts.DISCLAIMER[lang] + "_", "sources": [], "lang": lang})
    extra = ""
    if prev:
        extra = ("Предыдущий анализ (пользователь дополнил ситуацию, обнови выводы):\n" if lang == "ru" else "Алдыңғы талдау (пайдаланушы жағдайды толықтырды, қорытындыны жаңарт):\n") + prev + "\n\n" + ("Ситуация: " if lang == "ru" else "Жағдай: ")
    try:
        ans = llm.chat(build_messages(lang, prompts.ORACLE_FORMAT[lang], s, src, extra=extra), max_tokens=1300)
    except llm.LLMError as e:
        return err(str(e), e.status)
    return jsonify({"analysis": ans + "\n\n_" + prompts.DISCLAIMER[lang] + "_", "sources": public_sources(src), "lang": lang})


# ---------- Документы ----------
IMG = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}


@app.post("/api/analyze")
@app.post("/analyze-doc")
def analyze():
    lang = lang_of(request.form.get("lang"))
    focus = (request.form.get("focus") or "").strip()[:500]
    typed = (request.form.get("text_input") or "").strip()[:9000]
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
                import io
                from pypdf import PdfReader
                text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(raw)).pages) + "\n" + typed
            elif ext == "docx":
                import io
                import tempfile
                with tempfile.NamedTemporaryFile(suffix=".docx") as t:
                    t.write(raw)
                    t.flush()
                    text = read_docx(t.name) + "\n" + typed
            elif ext in ("txt", "md"):
                text = raw.decode("utf-8", "ignore") + "\n" + typed
            elif ext in IMG:
                if len(raw) > 4 * 1024 * 1024:
                    return err("Фото больше 4 МБ — уменьши его или вставь текст.")
                image_url = f"data:{IMG[ext]};base64,{base64.b64encode(raw).decode()}"
            else:
                return err("Поддерживаются PDF, DOCX, TXT и фото (PNG/JPG/WEBP).")
        except Exception as e:  # noqa: BLE001
            return err(f"Не удалось прочитать файл: {e}")
    text = text.strip()[:9000]
    if not text and not image_url:
        return err("Загрузи файл или вставь текст документа.")

    if image_url and not text:
        try:
            q = "Дословно перепиши весь текст на изображении (документ из Казахстана). Только текст, без комментариев."
            text = llm.vision([{"role": "user", "content": [{"type": "text", "text": q}, {"type": "image_url", "image_url": {"url": image_url}}]}], max_tokens=1500)
        except llm.LLMError as e:
            return err("Не удалось распознать фото: " + str(e), e.status)
        if not text.strip():
            return err("На фото не нашёл текста. Попробуй более чёткий снимок или вставь текст.")

    src = INDEX.search((focus + " " + text[:700]).strip(), lang, k=6, max_chars=5000)
    extra = ("Фокус пользователя: " + focus + "\n\n" if focus else "") + ("Документ (данные для анализа):\n<<<\n" + text + "\n>>>\n\nЗадача: " if lang == "ru" else "Құжат (талдауға арналған дерек):\n<<<\n" + text + "\n>>>\n\nТапсырма: ")
    try:
        ans = llm.chat(build_messages(lang, prompts.DOC_FORMAT[lang], "Проанализируй документ." if lang == "ru" else "Құжатты талда.", src, extra=extra), max_tokens=1400)
    except llm.LLMError as e:
        return err(str(e), e.status)
    return jsonify({"analysis": ans + "\n\n_" + prompts.DISCLAIMER[lang] + "_", "sources": public_sources(src), "lang": lang, "chars": len(text)})


# ---------- справочник ----------
@app.get("/api/laws")
def laws():
    return jsonify({"laws": INDEX.catalog(), "total": len(INDEX.docs)})


@app.get("/api/article")
def article():
    law, n = request.args.get("law", ""), request.args.get("n", "").strip()
    return jsonify({"results": INDEX.lookup(law, n)}) if law and n else err("Нужны law и n")


@app.get("/api/find")
def find():
    q = (request.args.get("q") or "").strip()[:300]
    lang = lang_of(request.args.get("lang"))
    if not q:
        return jsonify({"results": []})
    if limited():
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


@app.after_request
def headers(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    return resp


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Айтеке v{__version__}: законов {len(INDEX.laws)}, фрагментов {len(INDEX.docs)} → http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
