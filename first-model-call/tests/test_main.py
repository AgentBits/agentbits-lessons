import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import main  # noqa: E402


def test_cost_uses_price_per_million_tokens():
    assert main.cost(1_000_000, 0, cloud=True) == main.PRICE_IN
    assert main.cost(0, 1_000_000, cloud=True) == main.PRICE_OUT
    assert main.cost(500, 500, cloud=False) == 0.0


def test_requests_carry_the_same_question_and_limit():
    local = main.local_request("hi")
    cloud = main.cloud_request("hi")
    assert local["messages"][-1] == {"role": "user", "content": "hi"}
    assert cloud["messages"] == [{"role": "user", "content": "hi"}]
    assert local["options"]["num_predict"] == cloud["max_tokens"]
    assert cloud["model"] == "claude-opus-5-6"


class FakeOllama(BaseHTTPRequestHandler):
    """Answers like Ollama's /api/chat: one JSON line per piece."""

    def do_POST(self):
        sent = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert sent["model"] == main.LOCAL_MODEL
        lines = [{"message": {"content": "Tokens "}, "done": False},
                 {"message": {"content": "matter."}, "done": False},
                 {"message": {"content": ""}, "done": True,
                  "prompt_eval_count": 12, "eval_count": 3}]
        self.send_response(200)
        self.end_headers()
        for line in lines:
            self.wfile.write((json.dumps(line) + "\n").encode())

    def log_message(self, *args):
        pass


def test_ask_local_streams_text_and_reads_the_counts(monkeypatch):
    server = HTTPServer(("127.0.0.1", 0), FakeOllama)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(main, "LOCAL_URL",
                        f"http://127.0.0.1:{server.server_port}")
    shown = []
    text, tokens_in, tokens_out = main.ask_local("q", shown.append)
    server.shutdown()
    assert text == "Tokens matter."
    assert "".join(shown) == text
    assert (tokens_in, tokens_out) == (12, 3)


def test_unreachable_model_falls_back_to_a_sample(monkeypatch, capsys):
    monkeypatch.setattr(main, "LOCAL_URL", "http://127.0.0.1:9")
    result = main.run("laptop", "test", main.ask_local, cloud=False)
    assert result["sample"] and result["cost"] == 0.0
    assert "saved sample" in capsys.readouterr().out
