import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from aiteke.ingest import to_chunks, read_any  # noqa: E402
from aiteke.search import Index  # noqa: E402
from aiteke.textutil import clean_response  # noqa: E402

FX = os.path.join(ROOT, "tests", "fixtures")


@pytest.fixture(scope="module")
def ix():
    batch = []
    for f, lid, base, lang, name in [("test_ru.txt", "trudovoy", "trudovoy", "ru", "Трудовой кодекс РК"), ("test_kz.txt", "trudovoy_kaz", "trudovoy", "kz", "Еңбек кодексі")]:
        batch.append(({"id": lid, "base": base, "name": name, "lang": lang}, to_chunks(read_any(os.path.join(FX, f)))))
    return Index.from_chunks(batch)


def test_split_articles(ix):
    assert ix.laws["trudovoy"]["articles"] == 6
    assert ix.laws["trudovoy_kaz"]["articles"] == 6


def test_search_ru_finds_dismissal(ix):
    r = ix.search("Меня сокращают, как расторгнуть договор?", "ru", k=3)
    assert r and r[0]["article"] == "2"


def test_search_kz_prefers_kz(ix):
    r = ix.search("Жалақы кешіктірілді", "kz", k=3)
    assert r[0]["lang"] == "kz" and r[0]["article"] == "4"


def test_stem_handles_forms(ix):
    r = ix.search("вернуть залоги арендаторам", "ru", k=2)
    assert r[0]["article"] == "6"


def test_explicit_article_reference(ix):
    r = ix.search("что написано в ст. 5", "ru", k=3)
    assert r[0]["article"] == "5" and r[0]["lang"] == "ru"


def test_save_load_roundtrip(ix, tmp_path):
    p = str(tmp_path / "i.json.gz")
    ix.save(p)
    ix2 = Index.load(p)
    assert len(ix2.docs) == len(ix.docs)
    assert ix2.search("зарплата задержка", "ru")[0]["article"] == "4"


def test_clean_response_strips_foreign():
    assert clean_response("Привет 你好 мир  \n\n\n\nконец") == "Привет мир \n\nконец"
    assert "है" not in clean_response("текст है")


def test_empty_query():
    assert Index().search("что угодно") == []


@pytest.fixture()
def client(ix, tmp_path, monkeypatch):
    monkeypatch.setenv("AITEKE_MOCK_LLM", "1")
    import app as appmod
    appmod.INDEX = ix
    appmod.LIMITER.clear()
    return appmod.app.test_client()


def test_api_ask(client):
    r = client.post("/api/ask", json={"question": "Задерживают зарплату", "lang": "ru"})
    j = r.get_json()
    assert r.status_code == 200 and j["sources"] and "Это справочная" in j["answer"]


def test_api_ask_empty(client):
    assert client.post("/api/ask", json={"question": " "}).status_code == 400


def test_api_stream(client):
    r = client.post("/api/ask/stream", json={"question": "Отпуск работника", "lang": "ru"})
    lines = [l for l in r.data.decode().split("\n") if l]
    assert '"sources"' in lines[0] and '"done"' in lines[-1]


def test_api_oracle_no_percent_prompt(client):
    r = client.post("/api/oracle", json={"situation": "Работодатель сократил меня без уведомления", "lang": "ru"})
    assert r.status_code == 200 and r.get_json()["sources"]


def test_api_analyze_text(client):
    r = client.post("/api/analyze", data={"text_input": "Договор аренды: залог не возвращается никогда.", "lang": "ru"})
    assert r.status_code == 200


def test_api_analyze_rejects_empty(client):
    assert client.post("/api/analyze", data={"lang": "ru"}).status_code == 400


def test_rate_limit(client):
    import app as appmod
    appmod.LIMIT = 3
    codes = [client.post("/api/ask", json={"question": "отпуск"}).status_code for _ in range(5)]
    appmod.LIMIT = 12
    assert 429 in codes


def test_health_and_laws(client):
    assert client.get("/api/health").get_json()["status"] == "ok"
    assert len(client.get("/api/laws").get_json()["laws"]) == 2


def test_stem_unifies_case_forms():
    from aiteke.textutil import stem
    assert stem("кража") == stem("кражу") == stem("кражи")
    assert stem("увольнение") == stem("увольнения")


def test_colloquial_expansion(ix):
    from aiteke.textutil import weighted_tokens, stem
    w = weighted_tokens("меня уволили")
    assert stem("расторжение") in w and w[stem("уволили")] == 1.0
    r = ix.search("зарплату задерживают", "ru", k=2)
    assert r[0]["article"] == "4"


def test_pii_is_masked():
    from aiteke.security import mask_pii
    t, n = mask_pii("ИИН 990101300123, тел +7 (701) 123-45-67, карта 4400 4300 1234 5678, a@b.kz, KZ86125KZT5004100100")
    assert n == 5 and "990101300123" not in t and "123-45-67" not in t and "5678" not in t
    assert mask_pii("ст. 188 УК, срок 2 месяца, штраф 200 МРП, 01.07.2025")[1] == 0


def test_xff_spoofing_does_not_bypass_limit(client):
    import app as appmod
    appmod.LIMIT = 3
    codes = [client.post("/api/ask", json={"question": "отпуск"}, headers={"X-Forwarded-For": f"1.1.1.{i}"}).status_code for i in range(6)]
    appmod.LIMIT = 12
    assert codes.count(429) == 3


def test_security_headers_and_origin(client):
    r = client.get("/")
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"] and r.headers["X-Frame-Options"] == "DENY"
    assert client.post("/api/ask", json={"question": "отпуск"}, headers={"Origin": "https://evil.example"}).status_code == 403


@pytest.mark.parametrize("payload", [{"question": 5}, [1, 2], {"question": "отпуск", "history": "x"}, {"question": "а штраф?", "history": [{"role": [], "content": "x"}]}])
def test_odd_json_does_not_crash(client, payload):
    assert client.post("/api/ask", json=payload).status_code in (200, 400)


@pytest.mark.parametrize("name", ["a.pdf", "a.docx", "a.png"])
def test_fake_files_rejected(client, name):
    import io
    r = client.post("/api/analyze", data={"file": (io.BytesIO(b"not really"), name), "lang": "ru"})
    assert r.status_code == 400


def test_zip_bomb_docx_rejected(client):
    import io
    import zipfile
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", b"0" * (9 * 1024 * 1024))
    b.seek(0)
    r = client.post("/api/analyze", data={"file": (b, "bomb.docx"), "lang": "ru"})
    assert r.status_code == 400 and "большой" in r.get_json()["error"]


def test_full_article_is_assembled():
    ix = Index.from_chunks([({"id": "gk", "base": "gk", "name": "ГК", "lang": "ru"}, to_chunks("".join(f"Статья {n}. Заголовок {n}\n" + (("залог возврат срок " * 20 + "\n") * 8 if n == 3 else "прочее\n") for n in range(1, 7)) + ""))])
    r = ix.smart_search("залог возврат", "ru")
    assert r[0]["article"] == "3" and len(r[0]["text"]) > 1800 and r[0]["text"].count("Статья 3") == 1


def test_invented_article_is_flagged(ix):
    src = [{"article": "2", "text": "см. статью 4"}]
    assert ix.unverified_refs("по ст. 2 и ст. 4, а также ст. 999", src) == ["999"]


def test_search_terms_failure_is_silent(monkeypatch):
    from aiteke import llm
    monkeypatch.setenv("AITEKE_MOCK_LLM", "0")
    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:9")
    assert llm.search_terms("вопрос", "s") == ""


def test_draft(client):
    r = client.post("/api/draft", json={"situation": "Не платят зарплату два месяца, ИИН 990101300123", "kind": "salary", "lang": "ru"})
    j = r.get_json()
    assert r.status_code == 200 and j["masked"] == 1 and "Источник 1" not in j["draft"]
    assert client.post("/api/draft", json={"situation": "мало"}).status_code == 400


def test_system_prompt_has_today():
    from aiteke import prompts
    assert "Сегодня" in prompts.system("ru", "x")
