"""One short demo for each part of the lesson. main.py runs them."""
import textwrap

from models import embed
from rag import QUESTIONS, no_rag, retrieve, score, with_rag
from search import closeness, cosine, hybrid, keyword, rerank
from vectordb import VectorDB, by_size, dot, load_docs

DESK = "How much can I expense for a standing desk at home?"
ERROR = "My sync job shows error KL-4071. How do I fix it?"


def say(text, indent="  "):
    print(textwrap.fill(text, 76, initial_indent=indent,
                        subsequent_indent=indent))


def guess(db):
    """The model never saw these documents, so it makes up a policy."""
    for question, truth in [
            ("How long must my password be?", "16 characters"),
            ("How much extra am I paid for a week on call?", "$350"),
            ("How long do we keep application logs?", "90 days")]:
        print(f"{question}  (handbook: {truth})")
        say(no_rag(question))


def build(db):
    """What the database holds, and what one search returns."""
    row = db.rows[0]
    print(f"{len(load_docs())} documents -> {len(db.rows)} chunks, each "
          f"stored as {len(row['vector'])} numbers")
    print(f"First vector: {[round(x, 3) for x in row['vector'][:5]]}...")
    print(f"\nSearch: {DESK}")
    for hit in db.search(DESK):
        print(f"  {hit['score']:.2f}  {hit['id']:17} {hit['text'][:48]}...")


def compare(db):
    """Three scores agree on length-1 vectors, and split on others."""
    query = embed([DESK])[0]
    # Same direction, three times the length. Dot product rewards length,
    # so it picks the wrong chunk. all-minilm returns length 1, so it's safe.
    stretched = [{**row, "vector": [3 * x for x in row["vector"]]}
                 if row["text"].startswith("A monitor") else row
                 for row in db.rows]
    print(f"{DESK}\n{'':12}{'every length 1':30}monitor chunks 3x longer")
    for name, measure in [("cosine", cosine), ("dot product", dot),
                          ("Euclidean", closeness)]:
        tops = [max(rows, key=lambda row: measure(query, row["vector"]))
                for rows in (db.rows, stretched)]
        print(f"{name:12}" + "".join(f"{top['text'][:26] + '...':30}"
                                     for top in tops).rstrip())

    print(f"\n{ERROR}")
    vector = db.search(ERROR, len(db.rows))
    words = keyword(ERROR, db.rows)
    both = hybrid(vector, words)
    for name, rows in [("vector", vector), ("keyword", words),
                       ("hybrid", both), ("reranked", rerank(ERROR,
                                                             both[:5]))]:
        ids = [row["id"].replace("error-", "") for row in rows[:3]]
        place = [row["id"] for row in rows].index("error-kl-4071") + 1
        print(f"{name:12}right one is no. {place}   {', '.join(ids)}")


def real_database(db):
    """Qdrant and our 30 lines should give the same results."""
    from qdrant_store import QdrantDB
    qdrant = QdrantDB()
    qdrant.add(load_docs())
    print(f"{DESK}\n{'my 30 lines':32}Qdrant")
    mine = db.search(DESK, allow=lambda row: row["access"] == "everyone")
    for a, b in zip(mine, qdrant.search(DESK)):
        print(f"{a['score']:.3f}  {a['id']:25}{b['score']:.3f}  {b['id']}")


def traps(db):
    """Start naive, fix one trap at a time, and score all 20 each time."""
    cut = VectorDB()
    cut.add(load_docs(), by_size)
    # Every protection off. Each step below turns one on and keeps it on.
    options = {"latest": False, "reader": "manager", "floor": -1}

    def total(store):
        return score(lambda q: with_rag(store, q, **options)[0])

    print(f"{'naive RAG':44}{total(cut):2} of 20")
    before = cut
    for name, question, fix in [
            ("1. keep facts whole: chunk by paragraph", QUESTIONS[10], {}),
            ("2. drop policies a newer one replaced", QUESTIONS[1],
             {"latest": True}),
            ("3. search only what this reader may see", QUESTIONS[16],
             {"reader": "employee"}),
            ("4. no close match: say I don't know", QUESTIONS[18],
             {"floor": None})]:
        old, _ = with_rag(before, question["q"], **options)
        options.update(fix)
        before = db
        new, _ = with_rag(db, question["q"], **options)
        print(f"\n{name:44}{total(db):2} of 20")
        print(f"   {question['q']}")
        for label, answer in (("before", old), ("after ", new)):
            print(f"   {label}: " + textwrap.shorten(answer, 64,
                                                     placeholder="..."))


def find_floor(db):
    """Best match for questions with and without an answer."""
    best = {True: [], False: []}
    for item in QUESTIONS:
        ids = {row["id"] for row in retrieve(db, item["q"], 99, floor=-1)}
        rows = db.search(item["q"], 1, lambda row: row["id"] in ids)
        best[item["source"] is not None].append(rows[0]["score"])
    low, high = max(best[False]), min(best[True])
    print(f"No answer in the handbook: best match up to {low:.2f}\n"
          f"Answer in the handbook:    best match from {high:.2f}")
    if low < high:
        print(f"Put this in .env: FLOOR={(low + high) / 2:.2f}")
    else:
        print("They overlap, so no cutoff separates them. Try another "
              "model.")


STEPS = {"guess": guess, "db": build, "search": compare,
         "qdrant": real_database, "traps": traps, "floor": find_floor}
