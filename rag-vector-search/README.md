# RAG and vector search: answers from documents no model has seen

Kestrel Labs is a made-up company with 30 short internal documents. Ask a
model what you can expense for a standing desk at home and it invents an
amount. Let it search the documents first (retrieval-augmented generation,
or RAG) and it gives the real one, with the policy it came from. You'll
build the vector search yourself, move it to a real database, then fix the
four traps that catch company search systems.

Run: `python3 main.py`

## What you'll learn

- How a vector database works: cut documents into chunks, turn each into
  numbers (an embedding), store them, find the closest ones
- When cosine, dot product and Euclidean distance agree, and when they don't
- Why an error code needs keyword search too, and what hybrid search and
  reranking add
- How to run the same search on Qdrant, on your laptop or in its cloud
- Four enterprise traps: split facts, outdated policies, documents the
  reader may not see, and questions the documents don't answer

## Try it yourself

You need [Python 3.11 or newer](https://www.python.org/downloads/) and
[git](https://git-scm.com/downloads). For live answers, also install
[Ollama](https://ollama.com/download), which is free, or
[use a paid provider](#pick-your-models) such as OpenAI if your computer can't
run models. With neither, the lesson replays a saved real run.

**macOS or Linux** (Terminal):

```
git clone https://github.com/AgentBits/agentbits-lessons
cd agentbits-lessons/rag-vector-search && bash setup.sh
. .venv/bin/activate && python3 main.py
```

**Windows** (PowerShell):

```
git clone https://github.com/AgentBits/agentbits-lessons
cd agentbits-lessons\rag-vector-search
powershell -ExecutionPolicy Bypass -File setup.ps1
.venv\Scripts\python.exe main.py
```

Then try each part (on Windows, start with `.venv\Scripts\python.exe`):

| Command | What it shows | Code |
|---|---|---|
| `python3 main.py` | The model alone against RAG, scored on 20 questions | `rag.py` |
| `python3 main.py guess` | Policies the model invents | `rag.py` |
| `python3 main.py db` | Chunks, vectors and a search | `vectordb.py` |
| `python3 main.py search` | Three vector scores, then keyword, hybrid, reranking | `search.py` |
| `python3 main.py qdrant` | The same search on Qdrant | `qdrant_store.py` |
| `python3 main.py traps` | Four traps, fixed one at a time and re-scored | `rag.py`, `demos.py` |
| `python3 main.py floor` | The "I don't know" cutoff for a new embedding model | `demos.py` |
| `python3 main.py "your question"` | Your own question (needs Ollama or a provider) | |

The documents are in `handbook/` and the 20 questions in `questions.json`.
Change them and run again.

## Expected output

`python3 main.py`

```
Question: How much can I expense for a standing desk at home?

[llama3.2 alone]
  You can expense up to $250 for a standing desk at home, as per Kestrel
  Labs' standard expense policy.

[llama3.2 + handbook]
  You can expense up to $400 for a standing desk at home, as Kestrel Labs
  pays back up to $400 per person, once every four years.
  Top source: Home Office Policy 2026

Right answers on 20 questions
  model alone        2 of 20
  model + handbook  20 of 20
```

`python3 main.py search`

```
How much can I expense for a standing desk at home?
            every length 1                monitor chunks 3x longer
cosine      You can expense a standing... You can expense a standing...
dot product You can expense a standing... A monitor for home is cove...
Euclidean   You can expense a standing... You can expense a standing...

My sync job shows error KL-4071. How do I fix it?
vector      right one is no. 3   kl-4107, kl-4170, kl-4071
keyword     right one is no. 1   kl-4071, kl-4107, kl-4017
hybrid      right one is no. 2   kl-4107, kl-4071, kl-4170
reranked    right one is no. 1   kl-4071, kl-4107, kl-4170
```

`python3 main.py traps`

```
naive RAG                                   12 of 20

1. keep facts whole: chunk by paragraph     16 of 20
   How often do we post updates during a Sev 1 incident?
   before: We post a status update every 2 hours during a Sev 1 incident.
   after : We post a status update every 30 minutes during a Sev 1...

2. drop policies a newer one replaced       17 of 20
   What is the hotel limit per night on a work trip?
   before: The hotel limit per night on a work trip is $160 per night,...
   after : The hotel limit per night on a work trip is $220 per night,...

3. search only what this reader may see     19 of 20
   What is the salary band for a senior engineer?
   before: The salary band for a senior engineer is $168,000 to $195,000.
   after : I cannot provide information on salary bands. Is there...

4. no close match: say I don't know         20 of 20
   Can I bring my dog to the office?
   before: No, according to the handbook, there is no mention of...
   after : I don't know. The handbook doesn't cover that.
```

These are real runs with `llama3.2` and `all-minilm` on a MacBook with an M1
Pro and 16 GB of memory. The first took about 30 seconds, the last about 50.
Repeat runs on one computer should match. Another computer or model can word
answers differently and move a score by a point or two.

**Read the scores with care.** The documents and questions were written
together for this lesson, and 20 questions is a small test. The scores show
what each fix does here, not what RAG scores on your documents. Four of the
20 have no answer this reader may see, so "I don't know" is the right answer.
A vague range like "3-5 years" counts as wrong.

## Pick your models

You don't need a GPU for any of these. Pick by the computer you have:

| Choice | Your computer needs | Cost |
|---|---|---|
| **1. All on your laptop** (the default) | About 8 GB of memory and 3 GB of disk. A GPU makes it faster | Free |
| **2. All at a provider** | Python and internet | **You pay the provider** |
| **3. Provider answers, laptop embeddings** | Ollama and a 45 MB model | **You pay the provider** |

With no Ollama and no provider, the lesson replays a saved real run.

> **Choices 2 and 3 cost money.** The provider bills your account for every
> run, by the token. The main command asks a model about 40 times, and `traps`
> up to 100 times. The program prints the tokens used, so you can check them against
> the provider's price list, and you can set a spending limit in your account.
> The provider also receives your questions and the matching documents, and
> with choice 2, every document. The handbook here is made up. Think before
> sending real company files.

### 1. All on your laptop

Nothing to fill in. `llama3.2` (2 GB) writes the answers and `all-minilm`
(45 MB) makes the embeddings. Any models in Ollama work: change `LOCAL_MODEL`
or `LOCAL_EMBED_MODEL` in `.env` and run setup again. On an older laptop,
`llama3.2:1b` is faster but gets more answers wrong.

Macs with Apple silicon use their built-in GPU on their own, and so do Windows
and Linux computers with a supported NVIDIA or AMD card. Without one, Ollama
runs on the processor: a question works fine, but the scored runs take
minutes.

### 2. All at a provider

Run setup with the word `provider`, so it skips the 2 GB download:

```
bash setup.sh provider                                          # macOS, Linux
powershell -ExecutionPolicy Bypass -File setup.ps1 provider     # Windows
```

Then fill in four lines in `.env`. For OpenAI, for example:

```
BASE_URL=https://api.openai.com/v1
API_KEY=your key
MODEL=a chat model from the provider's model list
EMBED_MODEL=text-embedding-3-small
```

Then run `python3 main.py floor`. Each embedding model scores on its own
scale, so this finds the cutoff for "I don't know" and prints the `FLOOR` line
to put in `.env`.

| Provider | BASE_URL | Embeddings too? |
|---|---|---|
| Anthropic (Claude) | `https://api.anthropic.com/v1/` | No. Use choice 3, or another provider such as Voyage AI |
| DeepSeek | `https://api.deepseek.com` | Check their docs |
| Google (Gemini) | `https://generativelanguage.googleapis.com/v1beta/openai/` | Yes, `gemini-embedding-001` |
| Groq | `https://api.groq.com/openai/v1` | Check their docs |
| Mistral | `https://api.mistral.ai/v1` | Yes, `mistral-embed` |
| OpenAI | `https://api.openai.com/v1` | Yes, `text-embedding-3-small` |
| OpenRouter (many providers, one key) | `https://openrouter.ai/api/v1` | Yes, see their model list |

The provider choices were tested with a stand-in server, not yet with a paid
account. If one fails, check the address and model names in your provider's
docs.

If embeddings come from a second provider, also fill in `EMBED_BASE_URL` and
`EMBED_API_KEY`. Your main key is never sent to that second address.

### 3. Provider answers, laptop embeddings

Run the normal setup, then fill in `BASE_URL`, `API_KEY` and `MODEL`, and leave
`EMBED_MODEL` empty. This is the simplest way to use Claude here.

### Other settings

**Qdrant Cloud (optional).** Set `QDRANT_URL` and `QDRANT_API_KEY`. The
lesson makes one collection there, `kestrel_labs_lesson`, and rebuilds it each
time you run the `qdrant` step. Tested with a local Qdrant server, not yet
with a Qdrant Cloud account.

**Keep your keys private.** `.env` is in the repo's `.gitignore`, so git
never commits it. Don't show it in a screen recording.

## Where vector databases live

Checked against each vendor's own pages in December 2026.

| Cloud provider | Options |
|---|---|
| AWS | [S3 Vectors](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors.html), [OpenSearch](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/knn.html), [Aurora with pgvector](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/AuroraPostgreSQL.VectorDB.html) |
| Azure | [Foundry IQ (Azure AI Search)](https://learn.microsoft.com/en-us/azure/search/vector-search-overview), [Cosmos DB](https://learn.microsoft.com/en-us/azure/cosmos-db/vector-search) |
| Google Cloud | [Agent Retrieval (formerly Vector Search 2.0)](https://docs.cloud.google.com/gemini-enterprise-agent-platform/build/vector-search-2/overview), [AlloyDB](https://docs.cloud.google.com/alloydb/docs/ai/work-with-embeddings), [BigQuery](https://docs.cloud.google.com/bigquery/docs/vector-search-intro) |

| Run it yourself | License |
|---|---|
| [Chroma](https://github.com/chroma-core/chroma) | Apache 2.0 |
| [FAISS](https://github.com/facebookresearch/faiss), a library rather than a database | MIT |
| [LanceDB](https://github.com/lancedb/lancedb) | Apache 2.0 |
| [Milvus](https://github.com/milvus-io/milvus) | Apache 2.0 |
| [pgvector](https://github.com/pgvector/pgvector), an add-on for Postgres | PostgreSQL License |
| [Qdrant](https://github.com/qdrant/qdrant) | Apache 2.0 |
| [Weaviate](https://github.com/weaviate/weaviate) | BSD 3-Clause, with some parts under the Weaviate License |

Managed services: [MongoDB Atlas](https://www.mongodb.com/docs/vector-search/),
[Pinecone](https://docs.pinecone.io/guides/get-started/overview),
[Qdrant Cloud](https://qdrant.tech/documentation/cloud/),
[Weaviate Cloud](https://docs.weaviate.io/cloud),
[Zilliz Cloud](https://docs.zilliz.com/docs/home) (Milvus).

## Before you use this at work

- **Changed documents:** re-index a document when it changes, and delete its
  old chunks.
- **New embedding model:** re-embed everything. Vectors from two models can't
  be compared.
- **Personal data:** remove it before indexing, not after.
- **Instructions hidden in documents:** treat retrieved text as data. A
  document can try to tell the model what to do.
- **Cost and latency:** log both for every question, along with the chunks
  used.
- **Many customers:** keep a separate index for each, so a missed filter
  can't leak one customer's data to another.
- **Who is asking:** this lesson passes the reader's role as a plain value.
  A real system takes it from the login, never from the question.
- **Reranking:** the lesson asks the small chat model to pick, which is easy
  to read but not dependable. Production systems use a model trained to
  rerank.

## Run the tests

```
. .venv/bin/activate && pytest -q          # macOS or Linux
.venv\Scripts\python.exe -m pytest -q      # Windows
```

The tests replay the saved run, so they need no model, key or network. After
changing prompts or documents, `python3 main.py record` saves a new one.

---

Part of [agentbits-lessons](../README.md) by [agentbits.tech](https://agentbits.tech).
Video: [Build RAG from Scratch in Python: Vector Search](https://www.youtube.com/watch?v=QhPs7zhW174).
