"""Ways to rank chunks: three vector scores, keywords, hybrid, rerank."""
import math
import re
from collections import Counter

from models import chat
from vectordb import dot


def cosine(a, b):
    """Angle only: 1.0 means same direction, whatever the lengths."""
    return dot(a, b) / math.sqrt(dot(a, a) * dot(b, b))


def closeness(a, b):
    """Euclidean distance, negated so that bigger is better."""
    return -math.dist(a, b)


def words(text):
    return re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", text.lower())


def keyword(question, rows):
    """Rank by shared words. A word few chunks contain counts for more."""
    found = [set(words(row["text"])) for row in rows]
    seen_in = Counter(word for chunk in found for word in chunk)
    scores = [sum(math.log(1 + len(rows) / seen_in[word])
                  for word in set(words(question)) & chunk)
              for chunk in found]
    order = sorted(range(len(rows)), key=lambda i: -scores[i])
    return [{**rows[i], "score": scores[i]} for i in order if scores[i]]


def hybrid(*rankings):
    """Merge rankings by position, since their scores don't compare."""
    points, rows = Counter(), {}
    for ranking in rankings:
        for place, row in enumerate(ranking, start=1):
            points[row["text"]] += 1 / (60 + place)
            rows[row["text"]] = row
    return [{**rows[text], "score": score}
            for text, score in points.most_common()]


def rerank(question, rows):
    """Let a model read the few finalists and move the best one up."""
    listed = "\n".join(f"{i}. {row['text']}"
                       for i, row in enumerate(rows, start=1))
    reply = chat("Pick the passage that answers the question. "
                 "Reply with its number only.",
                 f"{listed}\n\nQuestion: {question}")
    pick = re.search(r"\d+", reply)
    best = int(pick.group()) - 1 if pick else 0
    if not 0 <= best < len(rows):
        best = 0
    return [rows[best]] + rows[:best] + rows[best + 1:]
