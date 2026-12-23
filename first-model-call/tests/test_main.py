import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import main  # noqa: E402


class FakeProvider(BaseHTTPRequestHandler):
    """Answers like any provider's /chat/completions, streaming pieces."""
    seen = {}

    def do_POST(self):
        size = int(self.headers["Content-Length"])
        FakeProvider.seen = {"body": json.loads(self.rfile.read(size)),
                             "auth": self.headers.get("Authorization"),
                             "path": self.path}
        if FakeProvider.seen["auth"] == "Bearer wrong":
            self.send_response(401)
            self.end_headers()
            return
        chunks = [{"choices": [{"delta": {"content": "Tokens "}}]},
                  {"choices": [{"delta": {"content": "matter."}}]},
                  {"choices": [], "usage": {"prompt_tokens": 12,
                                            "completion_tokens": 3}}]
        self.send_response(200)
        self.end_headers()
        for chunk in chunks:
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, *args):
        pass


def fake_provider():
    server = HTTPServer(("127.0.0.1", 0), FakeProvider)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/v1"


def test_request_is_the_common_chat_format():
    body = main.request_body("some-model", "hi")
    assert body["model"] == "some-model"
    assert body["messages"][-1] == {"role": "user", "content": "hi"}
    assert body["stream"] and body["stream_options"]["include_usage"]


def test_ask_streams_text_and_reads_the_counts():
    server, url = fake_provider()
    shown = []
    text, tokens_in, tokens_out = main.ask(url, "key", "m", "q",
                                           shown.append)
    server.shutdown()
    assert text == "Tokens matter." == "".join(shown)
    assert (tokens_in, tokens_out) == (12, 3)
    assert FakeProvider.seen["path"] == "/v1/chat/completions"
    assert FakeProvider.seen["auth"] == "Bearer key"
    assert "key" not in json.dumps(FakeProvider.seen["body"])


def test_laptop_sends_no_key():
    server, url = fake_provider()
    main.ask(url, "", "m", "q", lambda piece: None)
    server.shutdown()
    assert FakeProvider.seen["auth"] is None


def test_wrong_key_is_reported_plainly():
    server, url = fake_provider()
    try:
        main.ask(url, "wrong", "m", "q", lambda piece: None)
        assert False, "expected an error"
    except RuntimeError as err:
        assert "API_KEY not accepted" in str(err)
    server.shutdown()


def test_cost_needs_prices_and_laptop_is_free(monkeypatch):
    monkeypatch.delenv("PRICE_IN", raising=False)
    assert main.cost(100, 100, "cloud") is None
    monkeypatch.setenv("PRICE_IN", "4")
    monkeypatch.setenv("PRICE_OUT", "20")
    assert main.cost(1_000_000, 1_000_000, "cloud") == 24.0
    assert main.cost(100, 100, "laptop") == 0.0


def test_no_provider_falls_back_to_a_sample(monkeypatch, capsys):
    for name in ("BASE_URL", "MODEL", "API_KEY"):
        monkeypatch.delenv(name, raising=False)
    result = main.run("cloud")
    assert result["sample"]
    assert "set BASE_URL and MODEL" in capsys.readouterr().out
