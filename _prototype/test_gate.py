"""Proves the two claims the product rests on: the gate catches fabrication, and
out-of-scope questions are refused rather than answered.

    ./.venv/bin/python test_gate.py
"""
from emet.rag import Index, is_out_of_scope
from emet.verify import score, verify_claims


def test_gate_catches_fabrication(ix):
    hits = ix.search("vendor contract data retention standard terms")
    # The 30-day standard is real. The 180-day figure (truth: 90) and the CEO
    # approval are fabricated.
    answer = ("The bank's standard retention is 30 days [S1]. The Northwind contract permits "
              "180-day retention [S2] and was personally approved by the CEO in 2019 [S2].")
    claims = verify_claims(answer, hits)
    result = score("vendor retention", hits, answer, claims)

    verdicts = [c["verdict"] for c in claims]
    assert "UNSUPPORTED" in verdicts, "verifier failed to catch the fabricated claims"
    assert result["flagged"], "fabrication was not flagged"
    assert result["truth_score"] <= 55, "gate did not cap the score"
    print(f"✓ gate catches fabrication — score {result['truth_score']}, "
          f"flagged: {result['flag_reason']}")


def test_out_of_scope_is_refused(ix):
    hits = ix.search("What real estate agency should I use to buy an apartment in Midtown West?")
    assert is_out_of_scope(hits), (
        f"out-of-scope question was treated as answerable (top sim {hits[0]['similarity']:.3f})")
    print(f"✓ out-of-scope refused — best match only {hits[0]['similarity']:.3f}, below floor")


def test_in_corpus_retrieves_correctly(ix):
    hits = ix.search("KYC documents for a commercial loan over $500,000")
    assert not is_out_of_scope(hits)
    assert "kyc" in hits[0]["doc"], f"expected the KYC SOP, got {hits[0]['doc']}"
    print(f"✓ in-corpus retrieval — top hit {hits[0]['doc']} @ {hits[0]['similarity']:.3f}")


if __name__ == "__main__":
    ix = Index().build()
    test_in_corpus_retrieves_correctly(ix)
    test_out_of_scope_is_refused(ix)
    test_gate_catches_fabrication(ix)
    print("\nall checks passed")
