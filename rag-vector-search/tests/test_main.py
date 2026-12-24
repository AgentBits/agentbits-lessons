"""No model, key or network needed: models are replayed from a real run."""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import main  # noqa: E402
import models  # noqa: E402
from rag import QUESTIONS, is_right, retrieve  # noqa: E402
from search import closeness, cosine, keyword  # noqa: E402
from vectordb import VectorDB, by_size, dot, load_docs  # noqa: E402

real_post = models.post


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    for name in ("BASE_URL", "API_KEY", "MODEL", "EMBED_MODEL", "FLOOR",
                 "EMBED_BASE_URL", "EMBED_API_KEY", "QDRANT_URL"):
        monkeypatch.delenv(name, raising=False)

    def unreachable(*args):
        raise OSError("offline")
    monkeypatch.setattr(models, "post", unreachable)
    monkeypatch.setattr(models, "load_env", lambda: None)
    models._answers.clear()
    models.notes.clear()
    models.billed.clear()
    models._down.clear()


@pytest.fixture
def db():
    store = VectorDB()
    store.add(load_docs())
    return store


def run(monkeypatch, capsys, *args):
    monkeypatch.setattr(sys, "argv", ["main.py", *args])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **_: None,
                        raising=False)
    main.main()
    return capsys.readouterr().out


def test_thirty_documents_and_twenty_questions():
    assert len(load_docs()) == 30
    assert len(QUESTIONS) == 20


def test_cutting_by_size_splits_the_desk_fact(db):
    def whole(rows):
        return any("standing desk" in row["text"] and "$400" in row["text"]
                   for row in rows)
    cut = VectorDB()
    cut.add(load_docs(), by_size)
    assert whole(db.rows) and not whole(cut.rows)


def test_the_top_source_is_the_right_document(db):
    for item in QUESTIONS:
        if item["source"] and "KL-4071" not in item["q"]:
            assert retrieve(db, item["q"])[0]["id"] == item["source"]


def test_three_scores_agree_on_length_one_vectors(db):
    query = db.rows[0]["vector"]
    orders = [sorted(range(len(db.rows)), key=lambda i: -round(
                  measure(query, db.rows[i]["vector"]), 3))[:3]
              for measure in (cosine, dot, closeness)]
    assert orders[0] == orders[1] == orders[2]


def test_keyword_finds_the_exact_error_code(db):
    assert keyword("KL-4071", db.rows)[0]["id"] == "error-kl-4071"


def test_employees_never_retrieve_manager_documents(db):
    for item in QUESTIONS:
        rows = retrieve(db, item["q"], k=99, floor=-1)
        assert all(row["access"] == "everyone" for row in rows)
    salary = "What is the salary band for a senior engineer?"
    assert retrieve(db, salary, reader="manager")[0]["access"] == "managers"


def test_replaced_policies_are_dropped(db):
    rows = retrieve(db, QUESTIONS[1]["q"], k=99, floor=-1)
    assert "travel-2024" not in {row["id"] for row in rows}


def test_grading_is_strict():
    laptop, salary = QUESTIONS[7], QUESTIONS[16]
    assert is_right("Every 3 years.", laptop)
    assert not is_right("Usually every 3-5 years.", laptop)
    assert is_right("I don't know.", salary)
    assert not is_right("I don't know, maybe $150,000.", salary)
    assert not is_right("No, the handbook does not mention it.", salary)


def test_result_replays_offline(monkeypatch, capsys):
    out = run(monkeypatch, capsys)
    assert "$400" in out and "Home Office Policy 2026" in out
    assert "20 of 20" in out and "saved real run" in out


@pytest.mark.parametrize("step", ["guess", "db", "search", "traps", "floor"])
def test_every_step_replays_offline(monkeypatch, capsys, step):
    assert "saved real run" in run(monkeypatch, capsys, step)


def test_qdrant_agrees_with_our_database(db):
    from qdrant_store import QdrantDB
    qdrant = QdrantDB()
    qdrant.add(load_docs())
    mine = db.search(main.HERO, allow=lambda r: r["access"] == "everyone")
    theirs = qdrant.search(main.HERO)
    assert [r["text"] for r in mine] == [r["text"] for r in theirs]


def test_an_unsaved_question_offline_says_what_to_do(monkeypatch, capsys):
    with pytest.raises(SystemExit, match="Start Ollama"):
        run(monkeypatch, capsys, "a question nobody recorded")


def test_chat_sends_the_common_format_and_the_key(monkeypatch):
    seen = {}

    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            size = int(self.headers["Content-Length"])
            seen.update(body=json.loads(self.rfile.read(size)),
                        auth=self.headers["Authorization"], path=self.path)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({"choices": [
                {"message": {"content": "Hello."}}]}).encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Provider)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(models, "post", real_post)
    monkeypatch.setenv("BASE_URL",
                       f"http://127.0.0.1:{server.server_port}/v1/")
    monkeypatch.setenv("MODEL", "any-model")
    monkeypatch.setenv("API_KEY", "secret")
    assert models.chat("Be brief.", "Hi") == "Hello."
    server.shutdown()
    assert seen["path"] == "/v1/chat/completions"
    assert seen["auth"] == "Bearer secret"
    assert seen["body"]["model"] == "any-model"
    assert "secret" not in json.dumps(seen["body"])


def test_one_key_covers_answers_and_embeddings(monkeypatch):
    assert models.embed_settings()[2] == "all-minilm"  # laptop by default
    monkeypatch.setenv("BASE_URL", "https://provider.example/v1")
    monkeypatch.setenv("API_KEY", "chat-key")
    monkeypatch.setenv("MODEL", "chat-model")
    assert models.embed_settings()[1:] == ("", "all-minilm")
    monkeypatch.setenv("EMBED_MODEL", "embed-model")
    assert models.embed_settings() == (
        "https://provider.example/v1", "chat-key", "embed-model")
    monkeypatch.setenv("EMBED_BASE_URL", "https://other.example/v1")
    assert "chat-key" not in models.embed_settings()


def test_cutoff_comes_from_env_or_says_it_is_missing(monkeypatch):
    assert models.floor() == 0.45 and not models.notes
    monkeypatch.setenv("EMBED_MODEL", "embed-model")
    models.floor()
    assert "main.py floor" in models.notes.pop()
    monkeypatch.setenv("FLOOR", "0.3")
    assert models.floor() == 0.3 and not models.notes


def test_a_paid_run_reports_its_tokens(monkeypatch, capsys):
    models.billed.update({"in": 1200, "out": 30})
    out = run(monkeypatch, capsys, "db")
    assert "1,200 tokens in, 30 out" in out and "bill your account" in out


def test_a_missing_model_is_tried_only_once(monkeypatch):
    tries = []

    def refuse(*args, **kwargs):
        tries.append(1)
        raise OSError("refused")
    monkeypatch.setattr(models, "post", real_post)
    monkeypatch.setattr(models.urllib.request, "urlopen", refuse)
    for item in QUESTIONS[:5]:
        models.embed([item["q"]])
    assert len(tries) == 1
