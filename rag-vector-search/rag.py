"""Answer a question with or without the handbook, and score the answers.

RAG in one line: find the right passages, put them in the prompt, and ask.
Most wrong answers come from the finding, so retrieve() has the fixes.
See them one at a time: python3 main.py traps
"""
import json
import re
from pathlib import Path

from models import chat, floor as default_floor
from search import hybrid, keyword

QUESTIONS = json.loads((Path(__file__).parent / "questions.json")
                       .read_text(encoding="utf-8"))
ASSISTANT = ("You are the Kestrel Labs staff assistant. "
             "Answer in one short sentence.")
# Without "only", the model mixes in things it guessed.
GROUNDED = ASSISTANT + " Use only the handbook passages given."
# For scoring: ways to say "I don't know", and vague ranges like 3-5.
UNSURE = re.compile(r"(n.t|\bnot?|cannot) (\w+ ){0,2}(know|have|sure|aware|"
                    r"mention|specif|provide|information|state|find|answer)",
                    re.I)
RANGE = re.compile(r"\d+ ?(-|–|to) ?\d+")


def no_rag(question):
    """The model has only its training, which never saw this handbook."""
    return chat(ASSISTANT, question)


def retrieve(db, question, k=3, latest=True, reader="employee", floor=None):
    """Filter first, then rank. The model never sees a filtered chunk."""
    floor = default_floor() if floor is None else floor
    # Outdated policies: note the newest year of each one.
    newest = {}
    for row in db.rows:
        newest[row["policy"]] = max(row["year"],
                                    newest.get(row["policy"], ""))

    # Private documents: decide here, in code. Asking the model to keep a
    # secret it has already read is not access control.
    def allow(row):
        return ((not latest or row["year"] == newest[row["policy"]])
                and (row["access"] == "everyone" or reader == "manager"))

    # No answer: search always returns something, so drop weak matches.
    rows = [row for row in db.search(question, len(db.rows), allow)
            if row["score"] >= floor]
    return hybrid(rows, keyword(question, rows))[:k]


def with_rag(db, question, **options):
    """Returns the answer and the passages it was based on."""
    rows = retrieve(db, question, **options)
    if not rows:  # don't ask the model, or it will guess
        return "I don't know. The handbook doesn't cover that.", []
    passages = "\n".join(row["text"] for row in rows)
    return chat(GROUNDED, f"{passages}\n\nQuestion: {question}"), rows


def is_right(answer, item):
    """Strict: a vague range is wrong, and so is a guess with a hedge."""
    if item["source"] is None:  # nothing this reader may see answers it
        claims = re.search(r"\d|^(yes|no)\b,", answer, re.I)
        return bool(UNSURE.search(answer)) and not claims
    return bool(re.search(item["right"], RANGE.sub("", answer), re.I))


def score(answer_fn):
    """How many of the 20 questions get the right answer."""
    return sum(is_right(answer_fn(item["q"]), item) for item in QUESTIONS)
