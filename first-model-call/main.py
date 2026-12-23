"""Your first AI call: one question, two models.

One model runs on your laptop (Ollama: free, offline). The other runs in
the cloud (Claude: needs a key). Asking each takes the same three steps:
send a request, read the reply as it streams in, count the tokens.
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

LOCAL_MODEL = "llama3.2:1b"  # smallest and fastest; change it in .env
LOCAL_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
CLOUD_MODEL = "claude-opus-5-6"  # change it in .env
# US dollars per million tokens in, and out (list prices, Dec 2026).
PRICES = {
    "claude-opus-5-6": (4.00, 20.00),
    "claude-sonnet-5-6": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}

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
            key, sep, value = line.strip().partition("=")
            if sep and value and not key.startswith("#"):
                os.environ.setdefault(key, value.strip().strip('"'))


def local_request(question):
    """The JSON that leaves your program for the model on your laptop."""
    return {
        "model": LOCAL_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": question},
        ],
        "options": {"num_predict": MAX_TOKENS, "temperature": 0, "seed": 7},
        "stream": True,
    }


def cloud_request(question):
    """The same request for Claude: only the shape differs a little."""
    return {
        "model": CLOUD_MODEL,
        "max_tokens": MAX_TOKENS,
        "system": SYSTEM,
        "messages": [{"role": "user", "content": question}],
        "output_config": {"effort": "low"},  # a small question
    }


def ask_local(question, show):
    """Ollama streams one small JSON line per piece of the answer."""
    body = json.dumps(local_request(question)).encode()
    request = urllib.request.Request(
        LOCAL_URL + "/api/chat", data=body,
        headers={"Content-Type": "application/json"})
    pieces, tokens_in, tokens_out = [], 0, 0
    try:
        reply = urllib.request.urlopen(request, timeout=300)
    except urllib.error.HTTPError as err:  # Ollama runs, model missing
        raise RuntimeError("run: ollama pull " + LOCAL_MODEL) from err
    except urllib.error.URLError as err:
        raise RuntimeError("Ollama isn't running") from err
    with reply:
        for line in reply:
            chunk = json.loads(line)
            piece = chunk.get("message", {}).get("content", "")
            pieces.append(piece)
            show(piece)
            if chunk.get("done"):  # the last line carries the counts
                tokens_in = chunk.get("prompt_eval_count", 0)
                tokens_out = chunk.get("eval_count", 0)
    return "".join(pieces), tokens_in, tokens_out


def ask_cloud(question, show):
    """Claude's SDK sends the request and streams the answer back."""
    import anthropic  # only the cloud half needs it
    try:
        client = anthropic.Anthropic()  # finds your key or ant sign-in
        with client.messages.stream(**cloud_request(question)) as stream:
            for piece in stream.text_stream:
                show(piece)
            reply = stream.get_final_message()
    except TypeError as err:  # the SDK found no key and no sign-in
        raise RuntimeError("no key in .env") from err
    except anthropic.AuthenticationError as err:
        raise RuntimeError("key not accepted") from err
    except anthropic.AnthropicError as err:
        raise RuntimeError(type(err).__name__) from err
    if reply.stop_reason == "refusal":
        raise RuntimeError("the model declined to answer")
    text = "".join(b.text for b in reply.content if b.type == "text")
    return text, reply.usage.input_tokens, reply.usage.output_tokens


def cost(tokens_in, tokens_out, cloud):
    """Cloud models bill per token. Your laptop only costs electricity."""
    if not cloud:
        return 0.0
    price_in, price_out = PRICES.get(CLOUD_MODEL, PRICES["claude-opus-5-6"])
    return (tokens_in * price_in + tokens_out * price_out) / 1_000_000


def run(where, model, ask, cloud):
    """Ask one model, print the answer as it arrives, then the numbers."""
    print(f"\n[{where}] {model}\n  ", end="", flush=True)
    start, first, column = time.perf_counter(), [], [2]

    def show(piece):
        if piece and not first:
            first.append(time.perf_counter() - start)
        for char in piece:  # wrap long answers at about 74 characters
            if char == " " and column[0] > 72:
                char, column[0] = "\n  ", 1
            print(char, end="", flush=True)
            column[0] += 1

    try:
        text, tokens_in, tokens_out = ask(QUESTION, show)
        timing = (f"first words {first[0]:.1f} s, "
                  f"done {time.perf_counter() - start:.1f} s")
    except (OSError, RuntimeError, ImportError) as err:
        text, tokens_in, tokens_out = SAMPLES[where]
        show(text)
        timing = f"saved sample: {err}"
    price = cost(tokens_in, tokens_out, cloud)
    print(f"\n  {timing} | {tokens_in} tokens in, {tokens_out} out"
          f" | ${price:.5f}")
    return {"text": text, "in": tokens_in, "out": tokens_out,
            "cost": price, "sample": timing.startswith("saved")}


def main():
    global LOCAL_MODEL, CLOUD_MODEL
    load_env()
    LOCAL_MODEL = os.environ.get("OLLAMA_MODEL") or LOCAL_MODEL
    CLOUD_MODEL = os.environ.get("CLAUDE_MODEL") or CLOUD_MODEL
    if "--show-request" in sys.argv:
        print("Sent to your laptop:")
        print(json.dumps(local_request(QUESTION), indent=2))
        print("\nSent to the cloud:")
        print(json.dumps(cloud_request(QUESTION), indent=2))
        return
    print(f"Question: {QUESTION}")
    run("laptop", LOCAL_MODEL + ", offline", ask_local, cloud=False)
    run("cloud", CLOUD_MODEL, ask_cloud, cloud=True)
    print("\nSame question, same three steps. The address, the key and the "
          "bill change.")


if __name__ == "__main__":
    main()
