"""Talk to any model over plain HTTP: one call embeds, one call chats.

With no model running, both fall back to saved_run.json, a recording of a
real run, so the lesson still works anywhere.
"""
import base64
import hashlib
import json
import os
import struct
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
SAVED = HERE / "saved_run.json"
OLLAMA = "http://localhost:11434/v1"
notes = set()      # what the program should tell the reader at the end
billed = Counter()  # tokens sent to and received from a paid provider
_down = set()      # addresses that didn't answer, so we ask only once
_answers = {}      # the same prompt twice costs one call
_recording = None  # filled in by start_recording()


def load_env():
    """Read KEY=value lines from .env, so no extra package is needed."""
    path = HERE / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.split("#")[0].strip().partition("=")
        if sep and value.strip():
            os.environ.setdefault(key.strip(), value.strip().strip('"'))


def uses_provider():
    return bool(os.environ.get("BASE_URL") and os.environ.get("MODEL"))


def chat_settings():
    """Your provider if .env names one, else the model on your laptop."""
    env = os.environ.get
    if uses_provider():
        return env("BASE_URL"), env("API_KEY", ""), env("MODEL")
    return env("LOCAL_BASE_URL", OLLAMA), "", env("LOCAL_MODEL", "llama3.2")


def embed_settings():
    """EMBED_MODEL picks a provider's model. Without it, use the laptop."""
    env = os.environ.get
    if not env("EMBED_MODEL"):
        return (env("LOCAL_BASE_URL", OLLAMA), "",
                env("LOCAL_EMBED_MODEL", "all-minilm"))
    if env("EMBED_BASE_URL"):  # another address never gets your chat key
        return (env("EMBED_BASE_URL"), env("EMBED_API_KEY", ""),
                env("EMBED_MODEL"))
    return env("BASE_URL", OLLAMA), env("API_KEY", ""), env("EMBED_MODEL")


def floor():
    """The similarity below which a chunk is about something else."""
    if os.environ.get("FLOOR"):
        return float(os.environ["FLOOR"])
    model = embed_settings()[2]
    if model != "all-minilm":
        notes.add(f"No \"I don't know\" cutoff set for {model}. "
                  "Run: python3 main.py floor")
    return 0.45  # tuned for all-minilm


def post(settings, path, body):
    base_url, api_key, model = settings
    if base_url in _down:
        raise OSError(f"can't reach {base_url}")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    request = urllib.request.Request(
        base_url.rstrip("/") + path, headers=headers,
        data=json.dumps({"model": model, **body}).encode())
    try:
        with urllib.request.urlopen(request, timeout=120) as reply:
            answer = json.load(reply)
    except urllib.error.HTTPError as err:
        detail = err.read().decode(errors="replace")[:200]
        raise SystemExit(f"{model} at {base_url} said {err.code}: {detail}\n"
                         "Check .env, or run setup again to download it.")
    except OSError:
        _down.add(base_url)
        raise
    if "localhost" not in base_url and "127.0.0.1" not in base_url:
        usage = answer.get("usage") or {}
        billed["in"] += (usage.get("prompt_tokens")
                         or usage.get("total_tokens") or 0)
        billed["out"] += usage.get("completion_tokens") or 0
    return answer


def embed(texts):
    """Turn each text into a vector: a list of numbers for its meaning."""
    try:
        reply = post(embed_settings(), "/embeddings", {"input": texts})
        vectors = [row["embedding"] for row in reply["data"]]
    except OSError:
        return [_unpack(_saved("vectors", text)) for text in texts]
    if _recording:
        for text, vector in zip(texts, vectors):
            _recording["vectors"][_key(text)] = _pack(vector)
    return vectors


def chat(system, user):
    """One answer. Temperature 0 and a seed keep runs the same."""
    prompt = system + "\n" + user
    if prompt in _answers:
        return _answers[prompt]
    body = {"messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}]}
    if not uses_provider():  # some cloud models refuse these
        body.update(temperature=0, seed=7, max_tokens=120)
    try:
        reply = post(chat_settings(), "/chat/completions", body)
        text = reply["choices"][0]["message"]["content"] or ""
        text = " ".join(text.split())
    except OSError:
        text = _saved("answers", prompt)
    if _recording:
        _recording["answers"][_key(prompt)] = text
    _answers[prompt] = text
    return text


def start_recording():
    global _recording
    _recording = {"vectors": {}, "answers": {}}


def save_recording():
    SAVED.write_text(json.dumps(_recording, indent=0, sort_keys=True),
                     encoding="utf-8", newline="\n")


def _key(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _saved(kind, text):
    notes.add("No model reachable, so this is a saved real run. "
              "See README: Pick your models.")
    saved = json.loads(SAVED.read_text(encoding="utf-8"))[kind]
    if _key(text) not in saved:
        raise SystemExit("No model reachable, and the saved run doesn't "
                         "cover this.\nStart Ollama, or set a provider "
                         "in .env.")
    return saved[_key(text)]


def _pack(vector):  # half precision keeps the file small
    return base64.b64encode(struct.pack(f"<{len(vector)}e", *vector)).decode()


def _unpack(text):
    raw = base64.b64decode(text)
    return list(struct.unpack(f"<{len(raw) // 2}e", raw))
