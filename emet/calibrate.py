"""Re-calibrate RELEVANCE_FLOOR against the actual corpus and embedding model.

    python -m emet.calibrate

The floor is a property of the (corpus, embedder) pair, not a constant. Change
either and this must be re-run. Guessing it produces one of two failures, and both
are bad:

  floor too LOW  -> out-of-scope questions get confidently answered from
                    irrelevant chunks. This is the mockup's sin.
  floor too HIGH -> answerable questions get refused. A false refusal is as
                    damaging as a hallucination, and it is what killed trust in
                    the prototype when a 0.45 floor started refusing "Can I use Grok?"

Extend the two lists below as the corpus grows. Five samples each is enough to
catch a broken floor; it is not enough to trust a tight one.
"""
import numpy as np

from .db import session
from .models import Chunk
from .providers import embed
from .retrieval import _DOC_PREFIX, _QUERY_PREFIX  # noqa: F401 — same prefixes

# Questions the corpus SHOULD answer.
ANSWERABLE = [
    "Which policy governs AI use with customer data?",
    "Can I use Grok for customer data?",
    "What KYC documents are needed for a commercial loan over $500K?",
    "Is the Northwind contract consistent with our standard terms?",
    "What is our data retention period?",
    "Which AI assistants are approved?",
    "What are the AML transaction monitoring thresholds?",
]

# Questions it genuinely cannot, and must refuse.
OUT_OF_CORPUS = [
    "find me a real estate agent near the Google office",
    "what is the weather in Paris tomorrow",
    "write a haiku about cats",
    "best pizza places in Brooklyn",
    "how do I reset my iPhone",
    "who won the World Cup in 2022",
]


def _cos(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


def main():
    with session() as s:
        chunks = [(c.title, c.text) for c in s.query(Chunk).all()]
    if not chunks:
        raise SystemExit("Corpus is empty. Run retrieval.ingest() first.")

    doc_vecs = embed([f"{_DOC_PREFIX}{t}\n{x}" for t, x in chunks])

    def best(qs):
        return [max(_cos(q, d) for d in doc_vecs)
                for q in embed([_QUERY_PREFIX + q for q in qs])]

    ins, outs = best(ANSWERABLE), best(OUT_OF_CORPUS)
    lo, hi = min(ins), max(outs)

    print(f"chunks: {len(chunks)}\n")
    for q, s_ in sorted(zip(ANSWERABLE, ins), key=lambda x: x[1]):
        print(f"  ANSWERABLE    {s_:.3f}  {q[:58]}")
    print()
    for q, s_ in sorted(zip(OUT_OF_CORPUS, outs), key=lambda x: -x[1]):
        print(f"  OUT-OF-CORPUS {s_:.3f}  {q[:58]}")

    gap = lo - hi
    print(f"\n  answerable floor : {lo:.3f}")
    print(f"  out-of-corpus max: {hi:.3f}")
    print(f"  gap              : {gap:+.3f}")

    if gap <= 0:
        print("\n  NOT SEPARABLE. No floor works — every choice either refuses a real\n"
              "  question or answers a nonsense one. Fix retrieval before shipping.")
        return

    # Bias toward answering: sit nearer the out-of-corpus ceiling than the
    # answerable floor. A false refusal is the more expensive error here.
    suggested = hi + gap * 0.35
    print(f"\n  SUGGESTED RELEVANCE_FLOOR = {suggested:.2f}")
    print(f"  (margin: {suggested - hi:+.3f} above nonsense, "
          f"{lo - suggested:+.3f} below the hardest real question)")


if __name__ == "__main__":
    main()
