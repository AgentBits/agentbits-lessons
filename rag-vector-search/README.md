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
[Ollama](https://ollama.com/download), which is free. Without it, the lesson
replays a saved real run.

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

The setup script creates `.env` from `.env.example`. Open it in any text
editor.

**Laptop models (free, offline, no key).** `llama3.2` (2 GB) writes the
answers and `all-minilm` (45 MB) makes the vectors. Any chat and embedding
models in Ollama work: change `LOCAL_MODEL` or `EMBED_MODEL` and run setup
again. A new embedding model also needs a new `FLOOR` in `rag.py`, the cutoff
for "I don't know", because each model scores on its own scale. For faster
answers on an older laptop, try `llama3.2:1b`; it gets more
of them wrong.

**Do I need a GPU?** No. Ollama uses the processor when there's no graphics
card.

| Your computer | What to expect |
|---|---|
| Mac with Apple silicon (M1 or newer) | Uses the built-in GPU: fast |
| Windows or Linux with an NVIDIA or AMD card | Uses the card when its driver is installed: fast |
| No graphics card | Works, but the scored runs take minutes, not seconds |

Plan for 8 GB of memory and about 3 GB of free disk space.

**Cloud model for the answers (optional).** Fill in `BASE_URL`, `API_KEY` and
`MODEL`. The questions and the matching handbook passages are then sent to
that provider. The vectors still come from your laptop unless you change the
`EMBED_` lines too.

| Provider | BASE_URL |
|---|---|
| Anthropic (Claude) | `https://api.anthropic.com/v1/` |
| DeepSeek | `https://api.deepseek.com` |
| Google (Gemini) | `https://generativelanguage.googleapis.com/v1beta/openai/` |
| Groq | `https://api.groq.com/openai/v1` |
| Mistral | `https://api.mistral.ai/v1` |
| OpenAI | `https://api.openai.com/v1` |
| OpenRouter (many providers, one key) | `https://openrouter.ai/api/v1` |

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
Video: coming soon.
