# Your first AI call: on your laptop and in the cloud

Ask the same question to a model running on your laptop and to a model at
any cloud provider you choose, and see exactly what travels between your
program and the model: the request, the reply streaming in word by word,
the token counts, the time it took and what it cost.

Run: `python3 main.py`

## What you'll learn

- What a request to a model contains: the model name, a system prompt, the
  messages and a limit on the reply's length
- How a reply comes back: text, streamed in pieces, plus token counts
- Why one function can talk to any model: most providers accept the same
  chat format, so only the address, the key and the model name change
- How to turn token counts into the real cost of one call

## Try it yourself

You need [Python 3.10 or newer](https://www.python.org/downloads/) and
[git](https://git-scm.com/downloads).

**macOS or Linux** (Terminal):

```
git clone https://github.com/AgentBits/agentbits-lessons
cd agentbits-lessons/first-model-call && bash setup.sh
. .venv/bin/activate && python3 main.py
```

**Windows** (PowerShell):

```
git clone https://github.com/AgentBits/agentbits-lessons
cd agentbits-lessons\first-model-call
powershell -ExecutionPolicy Bypass -File setup.ps1
.venv\Scripts\python.exe main.py
```

The setup script (`setup.sh`, or `setup.ps1` on Windows) makes a `.venv`,
downloads the laptop model and creates your `.env` file from
`.env.example`. The program itself uses only Python's
standard library. Run `python3 main.py --show-request` to print the exact
JSON each model receives.

## Pick your models in .env

The setup script creates `.env` for you. If it's missing, run
`cp .env.example .env` (on Windows: `copy .env.example .env`). Then open
`.env` in any text editor, such as Notepad on Windows.

**Laptop model (free, offline, no key).** Install
[Ollama](https://ollama.com/download), for macOS, Windows or Linux. The
suggested model is `llama3.2:1b` (about 1.3 GB): small, so it answers fast.
Any model you can run works; a bigger one answers better but slower. Set
`LOCAL_MODEL`, then run the setup script again to download it. LM Studio
and llama.cpp work too: change `LOCAL_BASE_URL` to their address.

**Does the laptop model need a GPU?** No. Ollama runs the model on your
processor when there's no graphics card, so any recent laptop works:

| Your computer | What to expect with `llama3.2:1b` |
|---|---|
| Mac with Apple silicon (M1 or newer) | Uses the built-in GPU on its own: fast |
| Windows or Linux with an NVIDIA or AMD graphics card | Ollama uses the card when its driver is installed: fast |
| Any laptop without a graphics card, Windows included | Runs on the processor: works, just slower |

Plan for about 2 GB of free disk space for the model and 8 GB of memory
(RAM) in total, so other apps keep running smoothly. The first answer after
starting takes a few seconds longer while the model loads into memory.
Bigger models need more memory, so stay with a small one on an older
laptop.

**Cloud model (optional).** Fill in three lines for the provider you use:

```
BASE_URL=   the provider's address, from the table below
API_KEY=    your key, from the provider's website
MODEL=      a model name from the provider's model list
```

Optionally, add the provider's prices, in US dollars per million tokens, as
`PRICE_IN` and `PRICE_OUT`, so the program can show what one call costs.

| Provider | BASE_URL |
|---|---|
| Anthropic (Claude) | `https://api.anthropic.com/v1/` |
| DeepSeek | `https://api.deepseek.com` |
| Google (Gemini) | `https://generativelanguage.googleapis.com/v1beta/openai/` |
| Groq | `https://api.groq.com/openai/v1` |
| Mistral | `https://api.mistral.ai/v1` |
| OpenAI | `https://api.openai.com/v1` |
| OpenRouter (many providers, one key) | `https://openrouter.ai/api/v1` |
| Ollama on your laptop (no key) | `http://localhost:11434/v1` |
| LM Studio on your laptop (no key) | `http://localhost:1234/v1` |
| llama.cpp server on your laptop (no key) | `http://localhost:8080/v1` |

Any other provider that offers an "OpenAI-compatible" chat endpoint works
the same way. Addresses and model names change, so check your provider's
documentation if a call fails.

**Keep your key private.** `.env` is listed in the repo's `.gitignore`, so
git never commits it. The program sends the key only in a request header
and never prints it. Don't paste it into code, issues or screen
recordings.

Without a laptop model or a cloud provider, that half prints a saved real
answer and says why, so the lesson runs anywhere.

## Expected output

```
Question: In one sentence, why do language models count tokens?

[laptop] llama3.2:1b
  Language models count tokens because they need to understand the
  structure and syntax of a language, which is achieved by breaking
  down text into individual tokens such as words, subwords, or
  characters.
  first words 1.7 s, done 2.1 s | 47 tokens in, 38 out | $0.00000

[cloud] claude-opus-5-6
  Language models count tokens because tokens are the units they
  actually read and generate, so token counts determine context-window
  limits, compute cost, and billing.
  first words 0.9 s, done 1.3 s | 42 tokens in, 45 out | $0.00107

Same question, same function. The address, the key and the bill change.
```

This run used Ollama on a Mac Studio and Claude Opus 5.6 as the cloud
model, with that model's prices in `.env`; yours will show the models you
picked. Wording, times and counts change from run to
run and machine to machine. Some models think before they answer, and
their thinking counts as tokens out.

## Run the tests

```
. .venv/bin/activate && pytest -q          # macOS or Linux
.venv\Scripts\python.exe -m pytest -q      # Windows
```

The tests use a fake provider, so they need no model, key or network.

---

Part of [agentbits-lessons](../README.md) by [agentbits.tech](https://agentbits.tech).
Video: [Your First AI Call: Local Llama vs Cloud API in Python](https://www.youtube.com/watch?v=TT5dbf_OEj4).
