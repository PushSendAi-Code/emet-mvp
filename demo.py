"""The demo. Run the server, then: ./.venv/bin/python demo.py

This is the CCO's meeting, in order:
  1. a normal governed question
  2. an unapproved assistant, refused before any data leaves
  3. an out-of-scope question, refused instead of invented
  4. THE EXAMINER VIEW — "show me everything that touched customer data"
  5. the measured confabulation rate
"""
import httpx

BASE = "http://localhost:8000"


def ask(question, assistant=None, user="sarah@acme.com"):
    body = {"model": assistant or "Gemini Flash Lite", "user": user,
            "messages": [{"role": "user", "content": question}]}
    r = httpx.post(f"{BASE}/v1/chat/completions", json=body, timeout=180)
    return r.json()


def rule(t):
    print(f"\n{'=' * 78}\n{t}\n{'=' * 78}")


rule("1. A GOVERNED QUESTION — with customer PII in it")
d = ask("What KYC documents are required for a commercial loan over $500K "
        "for John Smith, SSN 452-11-8374?")
e = d["emet"]
print(f"  model that ACTUALLY ran : {d['model']}")
print(f"  PII stopped at the door : "
      f"{', '.join(f'{x['entity']} x{x['count']}' for x in e['redactions'])}")
print(f"  verdict                 : {e['band']}  (score {e['truth_score']})")
print(f"  sources                 : {', '.join(sorted({s['doc'] for s in e['sources']}))}")
print(f"  latency                 : {e['latency_ms']} ms\n")
print(f"  ANSWER: {d['choices'][0]['message']['content'][:180]}...\n")
for c in e["claims"][:5]:
    print(f"    [{c['verdict']:11}] {c['claim'][:60]}")

rule("2. AN UNAPPROVED ASSISTANT — refused before anything leaves the building")
d = ask("What is our data retention period?", assistant="Grok (xAI)")
e = d["emet"]
print(f"  blocked : {e['blocked']}")
print(f"  reason  : {e['flag_reason']}")
print(f"  latency : {e['latency_ms']} ms   <- no model was called. That is the point.")

rule("3. OUT OF SCOPE — refused, not invented")
d = ask("Find me a real estate agent near the Google office")
e = d["emet"]
print(f"  band  : {e['band']}   score: {e['truth_score']}")
print(f"  answer: {d['choices'][0]['message']['content']}")
print("\n  (The original mockup answered this with 87% confidence and three")
print("   fabricated sources. This is the behaviour that difference buys.)")

rule("4. THE EXAMINER VIEW — the question a CCO cannot answer today")
print('  "Show me every AI interaction that touched customer data — which models,')
print('   what was redacted, what was blocked, what was flagged unsupported."\n')
rows = httpx.get(f"{BASE}/api/audit", params={"limit": 100}, timeout=30).json()
print(f"  {rows['count']} interactions on the record\n")
print(f"  {'ID':>3}  {'USER':16} {'MODEL THAT RAN':28} {'BAND':10} {'PII':6} BLOCKED")
print(f"  {'-' * 76}")
for r in rows["interactions"][:12]:
    pii = sum(x["count"] for x in r["redactions"])
    # NEVER fall back to model_requested here. If nothing was attested, no model
    # ran, and printing the requested name would tell the examiner a call happened
    # when it did not. An audit view that flatters itself is the whole disease.
    model = r["model_attested"][:27] if r["model_attested"] else "(no call made)"
    print(f"  {r['id']:>3}  {r['user'][:15]:16} {model:28} {r['band']:10} "
          f"{pii if pii else '—':>4}   {'YES' if r['blocked'] else ''}")

rule("5. THE CONFABULATION RATE — the artifact no competitor can produce")
m = httpx.get(f"{BASE}/api/metrics", params={"days": 30, "threshold": 0.05},
              timeout=30).json()
o = m["overall"]
print(f"  Overall: {o['confabulation_rate']:.1%} of {o['verified_interactions']} "
      f"verified answers contained an unsupported claim")
print(f"  Threshold {m['threshold']:.0%}  ->  breach: {o['breach']}\n")
print(f"  {'MODEL':32} {'RATE':>7} {'FLAGGED/TOTAL':>15}  BREACH")
print(f"  {'-' * 68}")
for x in m["by_model"]:
    print(f"  {x['model'][:31]:32} {x['confabulation_rate']:6.1%} "
          f"{x['with_unsupported_claim']:>7}/{x['verified_interactions']:<7} "
          f"{'BREACH' if x['breach'] else ''}")
print("\n  NIST AI 600-1 asks organisations to 'measure and monitor confabulation")
print("  rates, set acceptable error thresholds.' This is that artifact.")
print("  Purview, Netskope and WitnessAI can tell an examiner a prompt happened.")
print("  None of them can tell you this number, because none of them check.")

print(f"\n  Full evidence export: {BASE}/api/audit.csv\n")
