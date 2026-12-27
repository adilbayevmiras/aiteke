"""Поиск по статьям: BM25 + подсказки по теме + прямой поиск «ст. 52»."""
import gzip
import json
import math
import os
import re
from collections import Counter, defaultdict

from . import registry
from .textutil import tokens, stem, weighted_tokens
PAGE_MARK = re.compile(r"(?m)^[ \t]*\d{1,4} / \d{1,4}[ \t]*(?:\n|$)")

ART_REF = re.compile(r"(?:\bст(?:атья|атьи|атье|атью|\.)?|\bбап(?:ы|та|қа)?)\s*[№#]?\s*(\d+(?:-\d+)?)", re.IGNORECASE)
ART_REF_KZ = re.compile(r"(\d+(?:-\d+)?)\s*-?\s*бап", re.IGNORECASE)
TITLE_BOOST = 2.0


class Index:
    def __init__(self):
        self.docs = []        # чанки
        self.laws = {}        # law_id -> {name, lang, base, articles}
        self.df = Counter()
        self.avgdl = 1.0
        self.tf = []          # Counter на чанк
        self.dl = []

    # ---------- построение ----------
    @classmethod
    def from_chunks(cls, laws_chunks):
        """laws_chunks: список (meta, chunks)."""
        ix = cls()
        for meta, chunks in laws_chunks:
            ix.laws[meta["id"]] = {**meta, "articles": len({c["article"] for c in chunks if c["article"]}), "chunks": len(chunks)}
            for c in chunks:
                ix.docs.append({**c, "law": meta["id"]})
        ix._finalize()
        return ix

    def _finalize(self):
        self.tf, self.dl, self.df = [], [], Counter()
        self.by_article = defaultdict(list)
        for i, d in enumerate(self.docs):
            toks = tokens(d["text"]) + tokens(d.get("title", "")) * 6
            c = Counter(toks)
            self.tf.append(c)
            self.dl.append(len(toks))
            for t in c:
                self.df[t] += 1
            if d.get("article"):
                self.by_article[d["article"]].append(i)
        n = max(len(self.docs), 1)
        self.avgdl = sum(self.dl) / n if self.dl else 1.0

    # ---------- хранение ----------
    def save(self, path):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with gzip.open(path, "wt", encoding="utf-8") as f:
            json.dump({"laws": self.laws, "docs": self.docs}, f, ensure_ascii=False)

    @classmethod
    def load(cls, path):
        ix = cls()
        if not os.path.exists(path):
            return ix
        with gzip.open(path, "rt", encoding="utf-8") as f:
            data = json.load(f)
        ix.laws, ix.docs = data["laws"], data["docs"]
        for d in ix.docs:   # номера страниц из PDF («84 / 175») не часть закона
            d["text"] = PAGE_MARK.sub("", d["text"])
        ix._finalize()
        return ix

    # ---------- запросы ----------
    @property
    def empty(self):
        return not self.docs

    def _idf(self, term):
        n = len(self.docs)
        df = self.df.get(term, 0)
        return math.log(1 + (n - df + 0.5) / (df + 0.5))

    def _topic_boost(self, q_stems):
        boosted = set()
        qs = set(q_stems)
        for lid, meta in self.laws.items():
            hs = registry.hints(meta.get("base", ""))
            if any(any(s.startswith(h) or h.startswith(s) for s in qs if len(s) >= 4) for h in map(stem, hs)):
                boosted.add(lid)
        return boosted

    def search(self, query, lang="ru", k=6, max_chars=6000, k1=1.4, b=0.75):
        qw = weighted_tokens(query)
        q = list(qw)
        if not q or self.empty:
            return []
        boosted = self._topic_boost(q)
        scored = []
        for i, d in enumerate(self.docs):
            tf = self.tf[i]
            s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if not f:
                    continue
                s += qw[t] * self._idf(t) * f * (k1 + 1) / (f + k1 * (1 - b + b * self.dl[i] / self.avgdl))
            if s <= 0:
                continue
            law = self.laws.get(d["law"], {})
            if law.get("lang") != lang:
                s *= 0.7
            if d["law"] in boosted:
                s *= 1.5
            scored.append((s, i))
        scored.sort(reverse=True)
        out, total, seen = [], 0, set()
        # явные ссылки на статьи в вопросе — всегда в начало
        for i in self.lookup_ids(query, lang, boosted):
            if i not in seen:
                seen.add(i)
                out.append((i, 99.0))
        for s, i in scored:
            if i in seen:
                continue
            seen.add(i)
            out.append((i, s))
        res, used = [], set()
        for i, s in out:
            d = self.docs[i]
            key = (d["law"], d.get("article"))
            if d.get("article") and key in used:
                continue  # одна статья — один фрагмент, чтобы выдача была разнообразной
            if total + len(d["text"]) > max_chars and res:
                continue
            used.add(key)
            res.append(self._public(i, s))
            total += len(d["text"])
            if len(res) >= k:
                break
        return res

    def lookup_ids(self, query, lang="ru", boosted=None):
        nums = [m.group(1) for m in ART_REF.finditer(query)] + [m.group(1) for m in ART_REF_KZ.finditer(query)]
        ids = []
        for n in dict.fromkeys(nums):
            cands = self.by_article.get(n, [])
            same = [i for i in cands if self.laws.get(self.docs[i]["law"], {}).get("lang") == lang] or cands
            if boosted:
                pref = [i for i in same if self.docs[i]["law"] in boosted]
                same = pref or same
            ids.extend(same[:3])
        return ids

    def smart_search(self, query, lang, extra_terms="", k=6, max_chars=7000):
        """Поиск по вопросу и (если есть) по юридическим терминам, затем верхние статьи целиком."""
        ranked, score = {}, {}
        queries = [query] + ([f"{query} {extra_terms}"] if extra_terms else [])
        for q in queries:
            for pos, r in enumerate(self.search(q, lang, k=k + 2, max_chars=10**6)):
                key = (r["law_id"], r["article"], None if r["article"] else r["text"][:60])
                ranked.setdefault(key, r)
                score[key] = score.get(key, 0) + 1 / (10 + pos)
        out, total = [], 0
        for n, key in enumerate(sorted(score, key=score.get, reverse=True)):
            if len(out) >= k:
                break
            r = dict(ranked[key])
            if r["article"] and n < 3:
                r["text"] = self.full_article(r["law_id"], r["article"], 3600 if n == 0 else 2400)
            r["text"] = r["text"][: 3600]
            if out and total + len(r["text"]) > max_chars:
                continue
            total += len(r["text"])
            out.append(r)
        return out

    def full_article(self, law_id, article, limit):
        """Длинная статья разрезана на части: собираем по порядку, чтобы не потерять сроки и исключения."""
        parts = [self.docs[i] for i in self.by_article.get(article, []) if self.docs[i]["law"] == law_id]
        text = "\n".join(p["text"] for p in parts)
        if len(text) <= limit:
            return text
        cut = text.rfind("\n", 0, limit)
        return text[: cut if cut > limit // 2 else limit] + "\n[статья приведена не полностью]"

    def unverified_refs(self, answer, sources):
        """Номера статей из ответа, которых нет ни в одном из найденных источников."""
        def nums(t):
            return [m.group(1) for m in ART_REF.finditer(t)] + [m.group(1) for m in ART_REF_KZ.finditer(t)]
        allowed = {s["article"] for s in sources if s.get("article")}
        for s in sources:
            allowed.update(nums(s["text"]))
        return sorted(set(nums(answer)) - allowed)

    def lookup(self, law_id, article):
        return [self._public(i, 0) for i in self.by_article.get(article, []) if self.docs[i]["law"] == law_id]

    def _public(self, i, score):
        d = self.docs[i]
        law = self.laws.get(d["law"], {})
        return {
            "law_id": d["law"], "law": law.get("name", d["law"]), "lang": law.get("lang"),
            "article": d.get("article"), "title": d.get("title", ""), "text": d["text"], "score": round(score, 2),
        }

    def catalog(self):
        return [{"id": k, "name": v["name"], "lang": v["lang"], "articles": v["articles"], "chunks": v["chunks"]} for k, v in sorted(self.laws.items())]
