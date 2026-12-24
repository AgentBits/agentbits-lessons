"""The same add and search, on a real database: Qdrant.

Qdrant adds what our 30 lines lack: an index for speed, storage on disk and
filters inside the search. See it run: python3 main.py qdrant
"""
import os

from qdrant_client import QdrantClient, models as q

from models import embed
from vectordb import by_paragraph

NAME = "kestrel_labs_lesson"  # add() rebuilds this collection


def connect():
    """No server needed on your laptop. One line moves it to the cloud."""
    if os.environ.get("QDRANT_URL"):
        return QdrantClient(url=os.environ["QDRANT_URL"],
                            api_key=os.environ.get("QDRANT_API_KEY"))
    return QdrantClient(":memory:")  # or path="qdrant_data" to keep it


class QdrantDB:
    def __init__(self):
        self.client = connect()

    def add(self, docs, chunker=by_paragraph):
        rows = [{**doc, "text": text} for doc in docs
                for text in chunker(doc)]
        vectors = embed([row["text"] for row in rows])
        if self.client.collection_exists(NAME):
            self.client.delete_collection(NAME)
        # The size must match the embedding model, so a new model means
        # building the collection again.
        self.client.create_collection(NAME, q.VectorParams(
            size=len(vectors[0]), distance=q.Distance.COSINE))
        if os.environ.get("QDRANT_URL"):  # a server needs this to filter
            self.client.create_payload_index(NAME, "access", "keyword")
        self.client.upsert(NAME, [
            q.PointStruct(id=i, vector=vector, payload=row)
            for i, (row, vector) in enumerate(zip(rows, vectors))])

    def search(self, question, k=3, access="everyone"):
        # The filter runs inside the database, so a chunk this reader may
        # not see never leaves it.
        only = q.Filter(must=[q.FieldCondition(
            key="access", match=q.MatchValue(value=access))])
        found = self.client.query_points(
            NAME, query=embed([question])[0], query_filter=only, limit=k)
        return [{**hit.payload, "score": hit.score} for hit in found.points]
