"""A vector database in about 30 lines: chunk, embed, store, search."""
from pathlib import Path

from models import embed

HANDBOOK = Path(__file__).parent / "handbook"


def load_docs():
    """Each file starts with title, policy, year and access lines."""
    docs = []
    for path in sorted(HANDBOOK.glob("*.md")):
        head, body = path.read_text(encoding="utf-8").split("\n\n", 1)
        doc = dict(line.split(": ", 1) for line in head.splitlines())
        docs.append({**doc, "id": path.stem, "body": body.strip()})
    return docs


def by_paragraph(doc):
    """Keep each paragraph whole, so a fact stays with its topic."""
    return [" ".join(part.split()) for part in doc["body"].split("\n\n")]


def by_size(doc, size=100):
    """The naive way: cut every 100 characters, even mid-sentence."""
    text = " ".join(doc["body"].split())
    return [text[i:i + size] for i in range(0, len(text), size)]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


class VectorDB:
    def __init__(self):
        self.rows = []  # one row per chunk: its text, vector and document

    def add(self, docs, chunker=by_paragraph):
        rows = [{**doc, "text": text} for doc in docs
                for text in chunker(doc)]
        for row, vector in zip(rows, embed([r["text"] for r in rows])):
            self.rows.append({**row, "vector": vector})

    def search(self, question, k=3, allow=lambda row: True):
        query = embed([question])[0]
        rows = [{**row, "score": dot(query, row["vector"])}
                for row in self.rows if allow(row)]
        return sorted(rows, key=lambda row: -row["score"])[:k]
