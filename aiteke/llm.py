"""Клиент LLM по OpenAI-совместимому API (Groq по умолчанию).

Без SDK — только requests, поэтому нет конфликтов версий (`proxies` и т.п.).
Чтобы сменить провайдера, достаточно переменных окружения:
LLM_BASE_URL, LLM_API_KEY (или GROQ_API_KEY), LLM_MODEL, LLM_FALLBACK_MODEL.
"""
import json
import os
import time

import requests

from .textutil import clean_response


class LLMError(Exception):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def cfg():
    return {
        "base": os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/"),
        "key": os.environ.get("LLM_API_KEY") or os.environ.get("GROQ_API_KEY", ""),
        "model": os.environ.get("LLM_MODEL", "openai/gpt-oss-120b"),
        "fallback": os.environ.get("LLM_FALLBACK_MODEL", "openai/gpt-oss-20b"),
        "vision": os.environ.get("LLM_VISION_MODEL", ""),
        "mock": os.environ.get("AITEKE_MOCK_LLM") == "1",
    }


def _payload(model, messages, max_tokens, temperature, stream):
    return {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature, "stream": stream}


def _tune(body):
    """gpt-oss — модели с рассуждением: даём запас токенов и просим не отдавать «мысли»."""
    if "gpt-oss" in body["model"]:
        body = {**body, "max_tokens": body["max_tokens"] + 1500, "reasoning_effort": "low", "include_reasoning": False}
    return body


_FOUND = {}


def _discover(c, kind="text"):
    """Если названная модель исчезла (404) — берём подходящую из /models."""
    if kind in _FOUND:
        return _FOUND[kind]
    try:
        r = requests.get(f"{c['base']}/models", timeout=20, headers={"Authorization": f"Bearer {c['key']}"})
        ids = [m["id"] for m in r.json().get("data", [])]
    except Exception:  # noqa: BLE001
        return []
    skip = ("whisper", "orpheus", "guard", "safety", "tts", "embed", "moderation")
    ids = [i for i in ids if not any(k in i.lower() for k in skip)]
    prefs = (("vision", "scout", "vl", "qwen", "gemma", "llama-4") if kind == "vision"
             else ("gpt-oss-120b", "gpt-oss-20b", "llama-3.3", "qwen", "llama"))
    ranked = [i for p in prefs for i in ids if p in i.lower()]
    out = list(dict.fromkeys(ranked or ids))[:2]
    _FOUND[kind] = out
    return out


def _post_models(c, body, models, stream=False):
    if not c["key"]:
        raise LLMError("Не задан ключ GROQ_API_KEY (или LLM_API_KEY). Добавь его в файл .env.", 500)
    last = None
    for mi, model in enumerate(models):
        body = _tune({**body, "model": model})
        for attempt in range(3):
            try:
                r = requests.post(f"{c['base']}/chat/completions", json=body, stream=stream, timeout=60,
                                  headers={"Authorization": f"Bearer {c['key']}", "Content-Type": "application/json"})
            except requests.RequestException as e:
                last = LLMError(f"Сеть: {e}")
                time.sleep(1 + attempt)
                continue
            if r.status_code == 200:
                return r
            if r.status_code in (429, 503):
                wait = min(float(r.headers.get("retry-after", 2)), 8)
                last = LLMError("Лимит запросов модели исчерпан, попробуй через минуту.", 429)
                if attempt < 2 and mi == 0:
                    time.sleep(wait)
                    continue
                break  # к запасной модели
            if r.status_code == 413:
                last = LLMError("Слишком большой запрос к модели.", 413)
                break
            try:
                msg = r.json().get("error", {}).get("message", r.text[:200])
            except Exception:  # noqa: BLE001
                msg = r.text[:200]
            if r.status_code in (400, 404) and ("model" in msg.lower()):
                last = LLMError(f"Модель {model} недоступна: {msg}", 404)
                break  # пробуем следующую
            raise LLMError(f"Модель вернула ошибку {r.status_code}: {msg}", 502)
    raise last or LLMError("Модель недоступна")


def _post(c, body, stream=False, kind="text"):
    first = body["model"]
    models = [first] + ([c["fallback"]] if kind == "text" and c["fallback"] and c["fallback"] != first else [])
    models = [m for m in models if m]
    try:
        return _post_models(c, body, models, stream)
    except LLMError as e:
        if e.status != 404:
            raise
        found = [m for m in _discover(c, kind) if m not in models]
        if not found:
            raise
        return _post_models(c, body, found, stream)


def search_terms(question, system_prompt):
    """Маленькая быстрая модель переводит вопрос в юридические термины. Не вышло — ищем по вопросу как есть."""
    c = cfg()
    if c["mock"] or not c["key"] or os.environ.get("AITEKE_REWRITE") == "0":
        return ""
    body = _tune(_payload(c["fallback"] or c["model"], [{"role": "system", "content": system_prompt}, {"role": "user", "content": question[:600]}], 80, 0, False))
    try:
        r = requests.post(f"{c['base']}/chat/completions", json=body, timeout=6, headers={"Authorization": f"Bearer {c['key']}"})
        r.raise_for_status()
        return clean_response(r.json()["choices"][0]["message"]["content"] or "")[:200]
    except Exception:  # noqa: BLE001
        return ""


def chat(messages, max_tokens=900, temperature=0.2, model=None):
    c = cfg()
    if c["mock"]:
        return mock_answer(messages)
    r = _post(c, _payload(model or c["model"], messages, max_tokens, temperature, False))
    return clean_response(r.json()["choices"][0]["message"]["content"] or "")


def chat_stream(messages, max_tokens=900, temperature=0.2):
    """Генератор кусков текста."""
    c = cfg()
    if c["mock"]:
        text = mock_answer(messages)
        for i in range(0, len(text), 18):
            time.sleep(0.015)
            yield text[i:i + 18]
        return
    r = _post(c, _payload(c["model"], messages, max_tokens, temperature, True), stream=True)
    r.encoding = "utf-8"
    for line in r.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        try:
            delta = json.loads(data)["choices"][0]["delta"].get("content") or ""
        except (ValueError, KeyError, IndexError):
            continue
        if delta:
            yield clean_response_chunk(delta)


def clean_response_chunk(s):
    from .textutil import _FOREIGN
    return _FOREIGN.sub("", s)


def vision(messages, max_tokens=1000):
    c = cfg()
    if c["mock"]:
        return mock_answer(messages)
    r = _post(c, _payload(c["vision"] or (_discover(c, "vision") or [""])[0], messages, max_tokens, 0.2, False), kind="vision")
    return clean_response(r.json()["choices"][0]["message"]["content"] or "")


def mock_answer(messages):
    last = messages[-1]["content"]
    if isinstance(last, list):
        last = " ".join(p.get("text", "") for p in last if isinstance(p, dict))
    return ("**Демо-режим (без реальной модели).** Это проверочный ответ для интерфейса.\n\n"
            "Согласно найденным нормам, работник вправе… [Источник 1]\n\n- пункт один\n- пункт два\n\n"
            f"Запрос был: «{last[-120:].strip()}»")
