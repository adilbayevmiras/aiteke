"""Чтение PDF/DOCX/TXT законов и нарезка по статьям."""
import re
import zipfile
from xml.etree import ElementTree as ET

from pypdf import PdfReader

ART_RU = re.compile(r"^\s*Статья\s+(\d+(?:-\d+)?)\s*[.\-–—]?\s*(.*)$", re.IGNORECASE)
ART_KZ = re.compile(r"^\s*(\d+(?:-\d+)?)\s*-\s*бап\s*[.\-–—]?\s*(.*)$", re.IGNORECASE)
MAX_CHUNK = 1800


def read_pdf(path: str) -> str:
    reader = PdfReader(path)
    return "\n".join((p.extract_text() or "") for p in reader.pages)


def read_docx(path: str) -> str:
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml")
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    root = ET.fromstring(xml)
    paras = []
    for p in root.iter("{%s}p" % ns["w"]):
        paras.append("".join(t.text or "" for t in p.iter("{%s}t" % ns["w"])))
    return "\n".join(paras)


def read_any(path: str) -> str:
    low = path.lower()
    if low.endswith(".pdf"):
        return read_pdf(path)
    if low.endswith(".docx"):
        return read_docx(path)
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def split_articles(text: str):
    """Возвращает список (номер_статьи|None, заголовок, текст)."""
    lines = [l.rstrip() for l in text.replace("\r", "").split("\n")]
    arts, cur = [], None
    for line in lines:
        m = ART_RU.match(line) or ART_KZ.match(line)
        if m and len(line) < 400:
            if cur:
                arts.append(cur)
            cur = [m.group(1), m.group(2).strip(), [line.strip()]]
        elif cur is not None:
            if line.strip():
                cur[2].append(line.strip())
    if cur:
        arts.append(cur)
    if len(arts) < 5:  # не нашли структуру статей — режем окнами
        return [(None, "", c) for c in window_chunks(text)]
    return [(a, t, "\n".join(body)) for a, t, body in arts]


def window_chunks(text: str, size: int = 1200, overlap: int = 150):
    text = re.sub(r"\s+\n", "\n", text)
    out, i = [], 0
    while i < len(text):
        out.append(text[i:i + size].strip())
        i += size - overlap
    return [c for c in out if len(c) > 40]


def to_chunks(text: str):
    """Статьи -> чанки не длиннее MAX_CHUNK (длинные статьи делятся на части)."""
    chunks = []
    for num, title, body in split_articles(text):
        if len(body) <= MAX_CHUNK:
            chunks.append({"article": num, "title": title, "text": body})
            continue
        parts, cur = [], ""
        for para in body.split("\n"):
            if len(cur) + len(para) + 1 > MAX_CHUNK and cur:
                parts.append(cur)
                cur = ""
            cur += para + "\n"
        if cur.strip():
            parts.append(cur)
        for k, p in enumerate(parts, 1):
            chunks.append({"article": num, "title": title, "text": p.strip(), "part": k, "parts": len(parts)})
    return chunks
