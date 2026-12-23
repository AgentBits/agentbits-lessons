"""Your first AI call: one question, two models.

One model runs on your laptop (free, offline, no key). The other runs at
any cloud provider you choose. The same function asks both: send a
request, read the reply as it streams in, count the tokens. Only the
address, the key and the model name change.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

QUESTION = "In one sentence, why do language models count tokens?"
SYSTEM = "You teach software engineers. Answer in one short sentence."
MAX_TOKENS = 1000  # a ceiling on the reply, not a target

# Real answers from a run on Dec 23, 2026, shown when a model can't be
# reached, so the lesson still runs anywhere.
SAMPLES = {
    "laptop": ("Language models count tokens because they need to process "
               "and analyze the input text, and tokens are the basic "
               "building blocks of text, allowing the model to identify "
               "and extract relevant information.", 47, 36),
    "cloud": ("Language models count tokens because tokens are the basic "
              "units they process, so the count determines what fits in "
              "the context window and drives compute cost, latency, and "
              "billing.", 42, 48),
}


def load_env():
    """Read KEY=value lines from .env, so no extra package is needed."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(path):
        return
    with open(path) as lines:
        for line in lines:
            key, sep, value = line.split("#")[0].strip().partition("=")
            if sep and value.strip():
                os.environ.setdefault(key.strip(), value.strip().strip('"'))


def settings(where):
    """Address, key and model for one side, from .env."""
    if where == "laptop":
        return (os.environ.get("LOCAL_BASE_URL", "http://localhost:11434/v1"),
                "", os.environ.get("LOCAL_MODEL", "llama3.2:1b"))
    return (os.environ.get("BASE_URL", ""), os.environ.get("API_KEY", ""),
            os.environ.get("MODEL", ""))


def request_body(model, question):
    """The JSON that leaves your program. Most providers accept it."""
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": question},
        ],
        "max_tokens": MAX_TOKENS,
        "stream": True,
        "stream_options": {"include_usage": True},  # token counts at the end
    }


def post(base_url, api_key, body):
    """Send the request. The key travels in a header, never in the body."""
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    request = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(), headers=headers)
    return urllib.request.urlopen(request, timeout=300)


def ask(base_url, api_key, model, question, show):
    """Stream one answer. Each piece arrives as a 'data: {...}' line."""
    if not base_url or not model:
        raise RuntimeError("set BASE_URL and MODEL in .env")
    body = request_body(model, question)
    try:
        reply = post(base_url, api_key, body)
    except urllib.error.HTTPError as err:
        detail = err.read().decode(errors="replace")
        if err.code == 400 and "max_completion_tokens" in detail:
            body["max_completion_tokens"] = body.pop("max_tokens")  # newer
            reply = post(base_url, api_key, body)          # field name
        elif err.code in (401, 403):
            raise RuntimeError("API_KEY not accepted") from err
        else:
            raise RuntimeError(f"provider said {err.code}") from err
    except urllib.error.URLError as err:
        raise RuntimeError(f"can't reach {base_url}") from err
    pieces, usage = [], {}
    with reply:
        for line in reply:
            line = line.decode().strip()
            if not line.startswith("data:") or line == "data: [DONE]":
                continue
            chunk = json.loads(line[5:])
            for choice in chunk.get("choices") or []:
                piece = (choice.get("delta") or {}).get("content") or ""
                pieces.append(piece)
                show(piece)
            usage = chunk.get("usage") or usage  # the last chunk has it
    return ("".join(pieces), usage.get("prompt_tokens", 0),
            usage.get("completion_tokens", 0))


def cost(tokens_in, tokens_out, where):
    """Your laptop only costs electricity. Clouds bill per token."""
    if where == "laptop":
        return 0.0
    try:  # prices change and differ by provider, so they live in .env
        price_in = float(os.environ["PRICE_IN"])
        price_out = float(os.environ["PRICE_OUT"])
    except (KeyError, ValueError):
        return None
    return (tokens_in * price_in + tokens_out * price_out) / 1_000_000


def run(where):
    """Ask one model, print the answer as it arrives, then the numbers."""
    base_url, api_key, model = settings(where)
    print(f"\n[{where}] {model or 'no model set'}\n  ", end="", flush=True)
    start, first, column = time.perf_counter(), [], [2]

    def show(piece):
        if piece and not first:
            first.append(time.perf_counter() - start)
        for char in piece:  # wrap long answers before 80 characters
            if char == " " and column[0] > 64:
                char, column[0] = "\n  ", 1
            print(char, end="", flush=True)
            column[0] += 1

    try:
        text, tokens_in, tokens_out = ask(base_url, api_key, model,
                                          QUESTION, show)
        timing = (f"first words {first[0] if first else 0:.1f} s, "
                  f"done {time.perf_counter() - start:.1f} s")
    except (OSError, RuntimeError, ValueError) as err:
        text, tokens_in, tokens_out = SAMPLES[where]
        show(text)
        timing = f"saved sample: {err}"
    price = cost(tokens_in, tokens_out, where)
    money = "set PRICE_IN, PRICE_OUT" if price is None else f"${price:.5f}"
    print(f"\n  {timing} | {tokens_in} tokens in, {tokens_out} out"
          f" | {money}")
    return {"text": text, "in": tokens_in, "out": tokens_out,
            "cost": price, "sample": timing.startswith("saved")}


def main():
    # Some Windows consoles can't print every character an answer may use.
    sys.stdout.reconfigure(errors="replace")
    load_env()
    if "--show-request" in sys.argv:
        for where in ("laptop", "cloud"):
            base_url, _, model = settings(where)
            print(f"Sent to {base_url or 'BASE_URL'}/chat/completions:")
            print(json.dumps(request_body(model, QUESTION), indent=2))
        return
    print(f"Question: {QUESTION}")
    run("laptop")
    run("cloud")
    print("\nSame question, same function. The address, the key and the "
          "bill change.")


if __name__ == "__main__":
    main()
