# Your first AI call: on your laptop and in the cloud

Ask the same question to a model running on your laptop and to one running
in the cloud, and see exactly what travels between your program and the
model: the request, the reply streaming in word by word, the token counts,
the time it took and what it cost.

Run: `python3 main.py`

## What you'll learn

- What a request to a model contains: the model name, a system prompt, the
  messages and a limit on the reply's length
- How a reply comes back: text, streamed in pieces, plus token counts
- Why local and cloud calls look almost the same: only the address, the key
  and the bill change
- How to turn token counts into the real cost of one call

## Try it yourself

```
git clone https://github.com/AgentBits/agentbits-lessons
cd agentbits-lessons/first-model-call && bash setup.sh
. .venv/bin/activate && python3 main.py
```

`setup.sh` makes a `.venv`, installs two packages, downloads the local
model and creates your `.env` file from `.env.example`. Run
`python3 main.py --show-request` to print the exact JSON each model
receives.

## Add your key (optional, for the cloud half)

The laptop half needs no key. For the cloud half:

1. `setup.sh` already made `.env` for you. If it's missing, run
   `cp .env.example .env`.
2. Open `.env` in any text editor and put your key after the `=`:
   ```
   ANTHROPIC_API_KEY=your-key-here
   ```
   Get a key at [platform.claude.com](https://platform.claude.com).
   Or skip the key and sign in once with `ant auth login`
   ([ant CLI](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)).
3. Run `python3 main.py`. The cloud half now shows Claude's live answer.

## Change the model

Both models are set in `.env`, next to your key:

```
OLLAMA_MODEL=llama3.2:3b        # laptop: bigger answers better, but slower
CLAUDE_MODEL=claude-haiku-5-5   # cloud: claude-opus-5-6 (default),
                                # claude-sonnet-5-6 or claude-haiku-5-5
```

After changing `OLLAMA_MODEL`, run `bash setup.sh` again to download the
new laptop model. The cost line uses each Claude model's own price.

Keep your key private: `.env` is listed in the repo's `.gitignore`, so git
never commits it, and the program never prints it. Don't paste it into
code, issues or screen recordings.

## Prerequisites

- Python 3.10 or newer
- **Local model (free, works offline):** [Ollama](https://ollama.com/download).
  `setup.sh` downloads Llama 3.2 1B, about 1.3 GB: the smallest and
  fastest. To try a bigger one, set `OLLAMA_MODEL` in `.env` and run
  `bash setup.sh` again. The first run loads the model into memory, so it
  starts slower than the runs after it.
- **Cloud model (optional):** Claude Opus 5.6, with a key or sign-in as in
  "Add your key" above. One run costs well under one cent.

Without Ollama or a key, that half prints a saved sample answer and says so,
so the lesson runs anywhere.

## Expected output

```
Question: In one sentence, why do language models count tokens?

[laptop] llama3.2:1b, offline
  Language models count tokens because they need to process and analyze the
  input text, and tokens are the basic building blocks of text, allowing the
  model to identify and extract relevant information.
  first words 1.7 s, done 2.1 s | 47 tokens in, 36 out | $0.00000

[cloud] claude-opus-5-6
  Language models count tokens because tokens are the basic units they process,
  so the count determines what fits in the context window and drives compute
  cost, latency, and billing.
  first words 2.0 s, done 2.4 s | 42 tokens in, 48 out | $0.00113

Same question, same three steps. The address, the key and the bill change.
```

This run was on a Mac Studio, the first run after the model downloaded.
Wording, times and counts change from run to run and machine to machine.
Claude's output tokens include its thinking, which is why it reports more
tokens out than words on screen.

## Run the tests

```
. .venv/bin/activate && pytest -q
```

The tests use a fake local model, so they need neither Ollama nor a key.

---

Part of [agentbits-lessons](../README.md) by [agentbits.tech](https://agentbits.tech).
Video: coming soon.
