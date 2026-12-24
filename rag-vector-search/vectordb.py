"""A vector database in about 30 lines: chunk, embed, store, search.

An embedding is a list of numbers for a text's meaning. Texts that mean
similar things get similar numbers, so searching is finding the closest
list. See it run: python3 main.py db
"""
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
    """Bigger means closer in meaning, when both have length 1."""
    return sum(x * y for x, y in zip(a, b))


class VectorDB:
    def __init__(self):
        self.rows = []  # one row per chunk: its text, vector and document

    def add(self, docs, chunker=by_paragraph):
        # Each chunk keeps its document's title, year and access, so a
        # search can filter on them and an answer can name its source.
        rows = [{**doc, "text": text} for doc in docs
                for text in chunker(doc)]
        for row, vector in zip(rows, embed([r["text"] for r in rows])):
            self.rows.append({**row, "vector": vector})

    def search(self, question, k=3, allow=lambda row: True):
        # The question must go through the same model as the chunks.
        query = embed([question])[0]
        # This compares every chunk. Real databases use an index instead.
        rows = [{**row, "score": dot(query, row["vector"])}
                for row in self.rows if allow(row)]
        return sorted(rows, key=lambda row: -row["score"])[:k]
