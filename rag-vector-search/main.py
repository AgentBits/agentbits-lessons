"""Answer questions from a company handbook no model has ever seen.

  python3 main.py               the result: model alone against RAG
  python3 main.py guess         what a model invents without the documents
  python3 main.py db            a vector database in 30 lines
  python3 main.py search        cosine, keyword, hybrid and reranking
  python3 main.py qdrant        the same search on a real database
  python3 main.py traps         four enterprise traps, fixed and re-scored
  python3 main.py floor         a cutoff for a new embedding model
  python3 main.py "question"    ask your own
"""
import sys

import demos
import models
from rag import no_rag, score, with_rag
from vectordb import VectorDB, load_docs

HERO = "How much can I expense for a standing desk at home?"


def answer_with_source(db, question):
    answer, rows = with_rag(db, question)
    demos.say(answer)
    if rows:
        print(f"  Top source: {rows[0]['title']} {rows[0]['year']}")


def result(db):
    model = models.chat_settings()[2]
    print(f"Question: {HERO}\n\n[{model} alone]")
    demos.say(no_rag(HERO))
    print(f"\n[{model} + handbook]")
    answer_with_source(db, HERO)
    print("\nRight answers on 20 questions")
    print("  model alone       ", end="", flush=True)
    print(f"{score(no_rag):2} of 20")
    print("  model + handbook  ", end="", flush=True)
    print(f"{score(lambda q: with_rag(db, q)[0]):2} of 20")


def main():
    # Some Windows consoles can't print every character an answer may use.
    sys.stdout.reconfigure(errors="replace")
    models.load_env()
    step = " ".join(sys.argv[1:])
    if step in ("-h", "--help"):
        print(__doc__)
        return
    db = VectorDB()
    db.add(load_docs())
    if not step:
        result(db)
    elif step == "record":  # refresh saved_run.json from live models
        models.start_recording()
        db = VectorDB()
        db.add(load_docs())
        for show in (result, *demos.STEPS.values()):
            show(db)
        models.save_recording()
    elif step in demos.STEPS:
        demos.STEPS[step](db)
    else:
        answer_with_source(db, step)
    if sum(models.billed.values()):
        models.notes.add(
            f"Paid provider used: {models.billed['in']:,} tokens in, "
            f"{models.billed['out']:,} out. They bill your account.")
    for note in sorted(models.notes):
        print(f"\n({note})")


if __name__ == "__main__":
    main()
