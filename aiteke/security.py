"""Защита: лимиты запросов, маскировка личных данных, проверка файлов, заголовки."""
import io
import os
import re
import time
import zipfile
from collections import deque
from threading import Lock
from urllib.parse import urlsplit

# ---------- лимиты ----------


class RateLimiter:
    """Скользящее окно в памяти процесса. Ключей не больше max_keys, чтобы память не росла."""

    def __init__(self, max_keys=5000):
        self.hits, self.max_keys, self.lock = {}, max_keys, Lock()

    def allow(self, key, limit, window):
        now = time.time()
        with self.lock:
            if key not in self.hits and len(self.hits) >= self.max_keys:
                for k in [k for k, q in self.hits.items() if not q or now - q[-1] > 3600]:
                    del self.hits[k]
                while len(self.hits) >= self.max_keys:
                    del self.hits[next(iter(self.hits))]
            q = self.hits.setdefault(key, deque())
            while q and now - q[0] > window:
                q.popleft()
            if len(q) >= limit:
                return False
            q.append(now)
            return True

    def clear(self):
        with self.lock:
            self.hits.clear()


def client_ip(request):
    """Адрес посетителя. X-Forwarded-For целиком доверять нельзя: его начало присылает сам клиент."""
    if os.environ.get("RENDER"):  # перед Render стоит Cloudflare, он перезаписывает этот заголовок
        ip = request.headers.get("CF-Connecting-IP") or request.headers.get("True-Client-IP")
        if ip:
            return ip.strip()[:64]
    return request.remote_addr or "?"


def same_origin(request):
    """Чужой сайт не должен тратить наш лимит руками своих посетителей."""
    origin = request.headers.get("Origin")
    return not origin or urlsplit(origin).netloc == request.host


# ---------- личные данные ----------
_PII = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[эл. почта]"),
    (re.compile(r"\bKZ\d{2}(?:\s?[A-Z0-9]{4}){4}\b", re.I), "[номер счёта]"),
    (re.compile(r"(?<!\d)(?:\d{4}[ -]?){3}\d{4}(?!\d)"), "[номер карты]"),
    (re.compile(r"(?<![\d.])(?:\+7|8)[\s\-(]{0,2}7\d{2}[\s\-)]{0,2}\d{3}[\s\-]?\d{2}[\s\-]?\d{2}(?!\d)"), "[телефон]"),
    (re.compile(r"(?<!\d)\d{12}(?!\d)"), "[ИИН/БИН]"),
    (re.compile(r"(?i)(удостоверени[ея][^\d\n]{0,25}|паспорт[^\d\n]{0,15}|куәлі[кг][^\d\n]{0,15})\d{8,9}(?!\d)"), r"\1[номер документа]"),
]


def mask_pii(text):
    """Возвращает (текст без личных номеров, сколько скрыто). Делается до отправки во внешнюю модель."""
    total = 0
    for rx, repl in _PII:
        text, n = rx.subn(repl, text)
        total += n
    return text, total


# ---------- файлы ----------
MAX_PDF_PAGES = 60
MAX_DOCX_XML = 8 * 1024 * 1024
MAX_EXTRACT = 40_000


class BadFile(ValueError):
    """Сообщение безопасно показать пользователю."""


def image_mime(raw):
    """Тип картинки по содержимому, а не по расширению."""
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    return None


def pdf_text(raw):
    from pypdf import PdfReader
    if not raw.startswith(b"%PDF"):
        raise BadFile("Это не PDF-файл.")
    reader = PdfReader(io.BytesIO(raw))
    if len(reader.pages) > MAX_PDF_PAGES:
        raise BadFile(f"В PDF больше {MAX_PDF_PAGES} страниц. Загрузи только нужные.")
    out, size, start = [], 0, time.monotonic()
    for page in reader.pages:
        out.append(page.extract_text() or "")
        size += len(out[-1])
        if size > MAX_EXTRACT or time.monotonic() - start > 20:
            break
    return "\n".join(out)


def docx_text(raw):
    from .ingest import read_docx
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            info = z.getinfo("word/document.xml")
            if info.file_size > MAX_DOCX_XML:
                raise BadFile("Документ слишком большой после распаковки.")
            head = z.read(info)
    except (zipfile.BadZipFile, KeyError) as e:
        raise BadFile("Это не DOCX-файл.") from e
    if b"<!DOCTYPE" in head or b"<!ENTITY" in head:
        raise BadFile("Документ содержит недопустимую разметку.")
    return read_docx(io.BytesIO(raw))


# ---------- заголовки ----------
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; "
       "connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


def apply_headers(request, resp):
    h = resp.headers
    h["Content-Security-Policy"] = CSP
    h["X-Content-Type-Options"] = "nosniff"
    h["X-Frame-Options"] = "DENY"
    h["Referrer-Policy"] = "no-referrer"
    h["Permissions-Policy"] = "camera=(), geolocation=(), payment=(), usb=(), microphone=(self)"
    h["Cross-Origin-Opener-Policy"] = "same-origin"
    if request.is_secure or request.headers.get("X-Forwarded-Proto") == "https":
        h["Strict-Transport-Security"] = "max-age=31536000"
    if request.path.startswith("/api/"):
        h["Cache-Control"] = "no-store"
    return resp
