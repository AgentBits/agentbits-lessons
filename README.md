# agentbits-lessons

Runnable code for the [agentbits.tech](https://agentbits.tech) lesson videos.
Each folder is one topic and runs on macOS, Linux and Windows: clone the repo,
run the folder's setup script (`bash setup.sh`, or `setup.ps1` on Windows),
then the run command in its README.

| Folder | What it teaches | Video |
|---|---|---|
| [first-model-call](first-model-call) | Call any model, on your laptop or at any cloud provider: request, streamed reply, tokens and cost | [watch](https://www.youtube.com/watch?v=TT5dbf_OEj4) |
| [rag-vector-search](rag-vector-search) | RAG on a company handbook: build a vector database, move it to Qdrant, and fix four enterprise traps | [watch](https://www.youtube.com/watch?v=QhPs7zhW174) |

Every folder's tests and program run each week, so the code in a video keeps
working as libraries change. A pull request runs only the folders it changes.

MIT licensed. See [LICENSE](LICENSE).
