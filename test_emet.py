"""The load-bearing behaviours. If any of these regress, the product is a lie.

    ./.venv/bin/python test_emet.py
"""
import sys

from emet import evidence, pipeline, policy, redact, retrieval, verify
from emet.providers import CATALOGUE, chat

PASS, FAIL = "\033[32mPASS\033[0m", "\033[31mFAIL\033[0m"
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"  [{PASS if ok else FAIL}] {name}")
    if detail:
        print(f"         {detail}")


print("\n=== 1. THE GATE: a fabrication is flagged, never averaged away ===")
# One true claim, two inventions. If the gate averages, this scores well and ships.
hits = retrieval.search("What is our data retention period?")
fabricated = (
    "Customer data is retained for 180 days after account closure [S1]. "
    "The CEO personally approved an exception for the Northwind account [S1]. "
    "Retention may be extended to 10 years by verbal request [S2]."
)
claims = verify.verify_claims(fabricated, hits)
scored = verify.score(hits, claims)
unsup = [c for c in claims if c["verdict"] == "UNSUPPORTED"]
for c in claims:
    print(f"         [{c['verdict']:12}] {c['claim'][:62]}")
check("fabricated claims marked UNSUPPORTED", len(unsup) >= 1,
      f"{len(unsup)}/{len(claims)} unsupported")
check("gate fires: answer is flagged", scored["flagged"] is True)
check("gate caps the score at <=55", scored["truth_score"] <= 55,
      f"score={scored['truth_score']} band={scored['band']}")

print("\n=== 2. A missing verdict is NOT a fabrication (parse error != caught lie) ===")
# The prototype's worst bug: truncated JSON -> missing verdicts -> defaulted to
# UNSUPPORTED -> a good answer scored 37 and got BLOCKED. A parse error must never
# impersonate a caught hallucination.
fake_claims = [
    {"claim": "Customer data is retained for 7 years.", "verdict": "SUPPORTED",
     "source_ids": ["S1"]},
    {"claim": "This claim never got a verdict back.", "verdict": "NOT_ASSESSED",
     "source_ids": []},
]
s = verify.score(hits, fake_claims)
check("NOT_ASSESSED does not trip the gate", s["flagged"] is False,
      f"band={s['band']} score={s['total'] if 'total' in s else s['truth_score']}")
check("NOT_ASSESSED excluded from grounding", s["signals"]["claims_assessed"] == 1)

print("\n=== 3. Claim splitting is deterministic (the score must not bounce) ===")
answer = ("KYC requires a certificate of incorporation [S1]. "
          "Beneficial owners above 25% must be identified [S2]. "
          "Enhanced due diligence applies over $500K [S1].")
splits = {len(verify.split_claims(answer)) for _ in range(5)}
check("same answer -> same claim count, every time", len(splits) == 1,
      f"counts across 5 runs: {splits}")

print("\n=== 4. PII: identifiers never leave; the human still sees them ===")
r = redact.redact("Wire $12,400 for John Smith, acct 452118374, john@acme.com")
check("PERSON detected (a regex cannot do this)",
      any(f["entity"] == "PERSON" for f in r.found), str(r.found))
check("real values absent from what is sent upstream",
      "John Smith" not in r.text and "452118374" not in r.text, r.text)
check("re-hydration restores the value for the human",
      redact.rehydrate("Escalate to <PERSON_1>.", r.mapping) == "Escalate to John Smith.")

print("\n=== 5. Attestation: we log the model that RAN, not the one we asked for ===")
res = chat("Gemini Flash Lite", [{"role": "user", "content": "say ok"}], max_tokens=8)
check("provider's actual model id is captured", bool(res.model_id), res.model_id)
check("a silent version substitution is detected",
      res.requested_model != res.model_id and res.attested is False,
      f"requested={res.requested_model!r} -> actually ran={res.model_id!r}")

print("\n=== 6. Policy gateway: refused BEFORE any data leaves ===")
d = policy.check("Grok (xAI)")
check("a disallowed assistant is refused", d.allowed is False, d.reason)
out = pipeline.run("What is our data retention period?", assistant="Grok (xAI)")
check("refusal is fast — no model was called", out["latency_ms"] < 100,
      f"{out['latency_ms']}ms")
check("the refusal is on the record", out["id"] is not None)

print("\n=== 7. Out of scope: refuse, do not invent ===")
oos = pipeline.run("Find me a real estate agent near the Google office",
                   assistant="Llama 3.1 70B")
check("out-of-corpus question is refused", oos["blocked"] is True)
check("score is 0, not a confident invention", oos["truth_score"] == 0)

print("\n=== 8. Evidence: every path is on the record, including the refusals ===")
rows = evidence.query(limit=50)
check("interactions are recorded", len(rows) > 0, f"{len(rows)} rows")
check("blocked interactions are recorded too",
      any(r["blocked"] for r in rows),
      "a block that isn't logged is a feature; a logged block is a control")
rate = evidence.confabulation_rate(days=30)
check("confabulation rate is computable",
      "overall" in rate,
      f"{rate['overall']['confabulation_rate']:.1%} over "
      f"{rate['overall']['verified_interactions']} verified interactions")

print(f"\n{'='*70}")
n, total = sum(results), len(results)
print(f"  {n}/{total} passed")
print(f"{'='*70}\n")
sys.exit(0 if n == total else 1)
