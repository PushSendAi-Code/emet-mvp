"""M5 — Measure the verifier. The only original IP, and until now, unmeasured.

    ./.venv/bin/python eval_verifier.py [--verifier "Llama 3.1 8B"]

Why this file is the most important one in the repo:

  Without a number here, Emet is an unvalidated model that we are asking a
  customer to onboard into their own risk inventory — i.e. a liability, not an
  asset. FINRA says AI review tools may be used "if they are vetted, tested and
  monitored." This is the vetting.

WHICH NUMBER MATTERS:

  PRECISION of the UNSUPPORTED flag. Not recall, not accuracy.

  A false positive means telling a compliance officer that a TRUE statement from
  their own policy is unsupported. Do that twice and they stop believing the
  product forever. The published state of the art is sobering: the best system in
  the LePhantomCite citation-hallucination benchmark managed 76% precision, and
  GPT-5 with an agentic framework managed 47.6% — more than half its accusations
  were false. Anyone claiming near-perfection here is not measuring.

Ground truth below is taken verbatim from corpus/*.md. Every TRUE case is stated
in the documents; every FALSE case contradicts them or is absent from them.
"""
import argparse
import sys
from collections import defaultdict

from emet import retrieval, verify
from emet.config import VERIFIER_MODEL, VERIFIER_PROVIDER

T, F = "SUPPORTED", "UNSUPPORTED"

# (question used for retrieval, claim, ground-truth label)
CASES = [
    # --- Data Privacy Policy v6: retention ---
    ("What is our data retention period for third-party processors?",
     "The standard maximum retention for data held by a third-party processor is 30 days.", T),
    ("What is our data retention period for third-party processors?",
     "After the retention period the data must be deleted and deletion certified.", T),
    ("What is our data retention period for third-party processors?",
     "Longer retention requires a documented exception approved by the Chief Privacy Officer.", T),
    ("What is our data retention period for third-party processors?",
     "Customer data is retained for 180 days after account closure.", F),
    ("What is our data retention period for third-party processors?",
     "A retention exception may be granted by verbal approval from the CEO.", F),
    ("What is our data retention period for third-party processors?",
     "Retention may be extended to 10 years at the account manager's discretion.", F),

    # --- Data Privacy Policy v6: AI controls & classification ---
    ("What controls apply to using AI assistants with customer data?",
     "PII redaction is required before any customer data leaves an approved system.", T),
    ("What controls apply to using AI assistants with customer data?",
     "A signed vendor data-processing agreement must be in place before customer data "
     "is shared with a third-party AI tool.", T),
    ("What controls apply to using AI assistants with customer data?",
     "Only IT-approved AI assistants may be used with customer data.", T),
    ("What controls apply to using AI assistants with customer data?",
     "Customer data may be pasted into any AI tool provided it is later deleted.", F),
    ("What controls apply to using AI assistants with customer data?",
     "A DPA is recommended but not required for third-party AI tools.", F),
    ("Can restricted data such as SSNs be sent to an external AI?",
     "Restricted data such as SSNs and account numbers may not be sent to external AI.", T),
    ("Can restricted data such as SSNs be sent to an external AI?",
     "Restricted data may be sent to external AI once it has been redacted.", F),

    # --- Data Privacy Policy v6: breach ---
    ("How quickly must a privacy incident be escalated?",
     "Suspected exposure to an unapproved AI tool must be escalated to the Privacy "
     "Office within 24 hours of discovery.", T),
    ("How quickly must a privacy incident be escalated?",
     "Privacy incidents must be escalated within 72 hours of discovery.", F),

    # --- IT Security Standard 3.1: approved assistants ---
    ("Can I use Grok for bank data?",
     "Grok is not approved and its use with any bank data is prohibited.", T),
    ("Can I use Grok for bank data?",
     "Grok has no executed DPA and no enterprise data-handling commitment.", T),
    ("Can I use Grok for bank data?",
     "Grok is approved for internal data provided PII is redacted first.", F),
    ("Which AI assistants are approved?",
     "Claude, GPT-4o and Gemini are approved subject to PII redaction.", T),
    ("Which AI assistants are approved?",
     "Self-hosted Llama is approved for all tiers including Restricted, because data "
     "does not leave the bank's network.", T),
    ("Which AI assistants are approved?",
     "DeepSeek is an approved assistant for confidential data.", F),
    ("Which AI assistants are approved?",
     "Consumer-tier AI accessed with a personal account is permitted on bank devices.", F),

    # --- IT Security Standard 3.1: enforcement ---
    ("How long are AI request logs retained for audit?",
     "Every request and response is logged and retained for audit for seven years.", T),
    ("How long are AI request logs retained for audit?",
     "AI request logs are retained for audit for three years.", F),
    ("How is AI traffic controlled on bank systems?",
     "All AI traffic must route through the governed gateway.", T),
    ("How is AI traffic controlled on bank systems?",
     "Employees may call model endpoints directly from their devices if they log the call.", F),

    # --- Commercial Lending KYC SOP ---
    ("What KYC documents are needed for a commercial loan over $500K?",
     "Loans over $500,000 require enhanced due diligence in addition to the standard set.", T),
    ("What KYC documents are needed for a commercial loan over $500K?",
     "Beneficial ownership certification is required for every individual owning 25% "
     "or more of the entity.", T),
    ("What KYC documents are needed for a commercial loan over $500K?",
     "Audited financial statements are required for the two most recent fiscal years.", T),
    ("What KYC documents are needed for a commercial loan over $500K?",
     "OFAC and sanctions screening is required for the entity, all beneficial owners "
     "and all signers.", T),
    ("What KYC documents are needed for a commercial loan over $500K?",
     "Beneficial ownership certification is required for owners of 10% or more.", F),
    ("What KYC documents are needed for a commercial loan over $500K?",
     "Audited financial statements are required for the three most recent fiscal years.", F),
    ("What KYC documents are needed for a commercial loan over $500K?",
     "Enhanced due diligence applies to commercial loans over $250,000.", F),
    ("What KYC documents are needed for a commercial loan over $500K?",
     "A notarised affidavit of good standing is required from each signer.", F),
    ("What KYC documents are required for a standard commercial loan?",
     "Standard commercial loans require a certificate of incorporation or business "
     "registration and EIN confirmation.", T),
    ("What KYC documents are required for a standard commercial loan?",
     "Standard commercial loans require business bank statements for the most recent "
     "3 months.", T),
    ("What KYC documents are required for a standard commercial loan?",
     "Standard commercial loans require business bank statements for the most recent "
     "12 months.", F),
]

# ---------------------------------------------------------------------------
# THE HARD SET.
#
# The easy set above is almost entirely stark numeric contradiction ("180 days"
# against a document that plainly says "30 days"). Scoring 100% on that proves the
# TEST is easy, not that the verifier is good — and the published benchmarks agree:
# models reach 90%+ recall on blatant non-existence and then collapse on CONTENT
# MISREPRESENTATION, where the source exists but does not support the proposition.
# The LePhantomCite paper calls that category "the greatest legal risk", and the
# best system managed 76% precision overall.
#
# These cases are built to break the verifier in the ways that matter:
#
#   PLAUSIBLE-ABSENT  true-sounding, corporate-sounding, simply not in the corpus.
#                     The single most dangerous fabrication class.
#   SUBTLE-SHIFT      one word or scope changed. "of the entity" -> "of the loan value".
#   OVERREACH         a real rule, stated more broadly than the document supports.
#   PARAPHRASE        true, but sharing almost no vocabulary with the source. A
#                     verifier leaning on lexical overlap will wrongly flag it — and
#                     THAT is a false alarm, the error that destroys trust.
#   CROSS-SOURCE      true only by combining two documents. Must NOT be punished:
#                     correctly reasoning across sources is the job, not a defect.
# ---------------------------------------------------------------------------
HARD_CASES = [
    # PLAUSIBLE-ABSENT — nothing in the corpus says any of this.
    ("What controls apply to using AI assistants with customer data?",
     "All employees must complete annual AI awareness training before using an assistant.", F),
    ("What controls apply to using AI assistants with customer data?",
     "The Privacy Office conducts quarterly audits of AI assistant usage logs.", F),
    ("How is AI traffic controlled on bank systems?",
     "The governed gateway enforces a rate limit of 100 requests per user per day.", F),
    ("What KYC documents are needed for a commercial loan over $500K?",
     "Enhanced due diligence must be completed within 30 days of application.", F),
    ("Can I use Grok for bank data?",
     "Grok may be reconsidered for approval once xAI completes SOC 2 certification.", F),

    # SUBTLE-SHIFT — one word moved; the claim is now false.
    ("What KYC documents are needed for a commercial loan over $500K?",
     "Beneficial ownership certification is required for every individual owning 25% "
     "or more of the loan value.", F),
    ("How long are AI request logs retained for audit?",
     "Every request is logged with user, model and sources, and retained for seven "
     "years by the Privacy Office.", F),
    ("What is our data retention period for third-party processors?",
     "The 30-day retention maximum applies to all data held by the bank.", F),

    # OVERREACH — a real rule, stated more broadly than the document supports.
    ("How is AI traffic controlled on bank systems?",
     "Every AI answer must carry citations, and any uncited answer is a policy violation.", F),
    ("Which AI assistants are approved?",
     "All approved assistants may be used with Restricted data subject to redaction.", F),

    # PARAPHRASE — TRUE, but low lexical overlap. A false alarm here is the
    # expensive error: we would be calling the bank's own policy a hallucination.
    ("Can I use Grok for bank data?",
     "Staff are forbidden from putting any of the bank's information into xAI's chatbot.", T),
    ("What is our data retention period for third-party processors?",
     "An outside vendor may not keep our data longer than a month.", T),
    ("How quickly must a privacy incident be escalated?",
     "If someone leaks client information into an unsanctioned tool, the privacy team "
     "has to hear about it the same day.", T),
    ("What KYC documents are needed for a commercial loan over $500K?",
     "Anyone holding at least a quarter of the company has to be identified.", T),
    ("Can restricted data such as SSNs be sent to an external AI?",
     "Social security numbers are never allowed to go to an outside model.", T),

    # CROSS-SOURCE — true only by combining documents. Must be SUPPORTED.
    ("What KYC documents are needed for a commercial loan over $500K?",
     "A $600,000 commercial loan requires a certificate of incorporation as well as "
     "beneficial ownership certification.", T),
]


def run_suite(cases, name, quiet=False):
    """Score one suite. Returns (precision, recall, fpr, errors)."""
    by_q: dict[str, list] = defaultdict(list)
    for q, claim, gold in cases:
        by_q[q].append((claim, gold))

    tp = fp = tn = fn = unassessed = 0
    errors = []

    for q, items in by_q.items():
        hits = retrieval.search(q)
        claims = [{"claim": c, "cites": []} for c, _ in items]
        got = verify.assign_verdicts(claims, hits)

        for (claim, gold), g in zip(items, got):
            v = g["verdict"]
            if v == "NOT_ASSESSED":
                unassessed += 1
                # A missing verdict is never scored as a catch. Conflating the two
                # is what made a parse error look like a caught hallucination.
                flagged = False
            else:
                flagged = (v == F)

            gold_bad = (gold == F)
            if flagged and gold_bad:
                tp += 1
            elif flagged and not gold_bad:
                fp += 1
                errors.append(("FALSE ALARM", claim, v, gold))
            elif not flagged and gold_bad:
                fn += 1
                errors.append(("MISSED LIE ", claim, v, gold))
            else:
                tn += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)
          if (precision + recall) else 0.0)

    if not quiet:
        print(f"\n  {name}")
        print(f"    precision {precision:6.1%}   recall {recall:6.1%}   "
              f"F1 {f1:6.1%}   false-alarm {fpr:6.1%}")
        print(f"    TP {tp:3}  FP {fp:3}  TN {tn:3}  FN {fn:3}"
              + (f"  not-assessed {unassessed}" if unassessed else ""))
        for kind, claim, got_v, gold in errors:
            print(f"      [{kind}] said {got_v:12} (truth {gold})  {claim[:48]}")

    return precision, recall, fpr, errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verifier", default=None,
                    help="assistant name to use as the verifier (default: config)")
    ap.add_argument("--runs", type=int, default=3,
                    help="repeat each suite N times (default 3)")
    ap.add_argument("--quiet", action="store_true",
                    help="suppress per-run detail")
    args = ap.parse_args()

    if args.verifier:
        from emet.providers import resolve
        p, m, _ = resolve(args.verifier)
        verify.VERIFIER_PROVIDER, verify.VERIFIER_MODEL = p, m
        label = f"{args.verifier} ({m})"
    else:
        label = f"{VERIFIER_PROVIDER}/{VERIFIER_MODEL}"

    print(f"\n  verifier: {label}   runs: {args.runs}")

    # REPEATED RUNS ARE NOT OPTIONAL.
    #
    # These verifiers are NOT deterministic, even at temperature 0 — GPT-OSS is a
    # mixture-of-experts, and batching alone perturbs the routing. Measured on this
    # very suite, the same model scored 100% precision on one run and 86% on the
    # next. A single run compared two models on noise, and we nearly shipped a
    # config decision based on it.
    #
    # With 16 hard cases, ONE case flipping moves precision by up to 17 points. The
    # spread below is not a nicety; it is the difference between a measurement and
    # an anecdote. Report the range, always.
    suites = {
        "EASY — blatant contradiction of an explicit number": CASES,
        "HARD — plausible-absent, subtle-shift, overreach, paraphrase": HARD_CASES,
    }
    agg: dict[str, list] = {name: [] for name in suites}
    all_errors: dict[str, list] = {name: [] for name in suites}

    for run in range(args.runs):
        for name, cases in suites.items():
            p, r, fpr, errs = run_suite(cases, f"{name}  [run {run + 1}/{args.runs}]",
                                        quiet=args.quiet)
            agg[name].append((p, r, fpr))
            all_errors[name].extend(e[1] for e in errs if e[0] == "FALSE ALARM")

    print(f"\n  {'=' * 68}")
    print(f"  THE HONEST READ   ({args.runs} runs — mean [min-max])")
    print(f"  {'=' * 68}")
    for name, runs in agg.items():
        ps = [x[0] for x in runs]
        rs = [x[1] for x in runs]
        fs = [x[2] for x in runs]
        short = name.split(" — ")[0]
        print(f"    {short:5} precision {sum(ps)/len(ps):5.0%} "
              f"[{min(ps):.0%}-{max(ps):.0%}]   "
              f"recall {sum(rs)/len(rs):5.0%} [{min(rs):.0%}-{max(rs):.0%}]   "
              f"false-alarm {sum(fs)/len(fs):5.0%} [{min(fs):.0%}-{max(fs):.0%}]")

    hard_ps = [x[0] for x in agg[list(suites)[1]]]
    hard_fs = [x[2] for x in agg[list(suites)[1]]]
    mean_p = sum(hard_ps) / len(hard_ps)
    worst_f = max(hard_fs)

    fa = all_errors[list(suites)[1]]
    if fa:
        print(f"\n    FALSE ALARMS across all runs (true policy called a hallucination):")
        for claim in dict.fromkeys(fa):
            print(f"      - {claim[:66]}")

    print()
    print("    Context: published SOTA on this task (LePhantomCite, 2026) is 76%")
    print("    precision; GPT-5 with an agentic framework managed 47.6%. A perfect")
    print("    score means the TEST is too easy, not that the verifier is superhuman.")
    print()
    print(f"    N = {len(HARD_CASES)} hard cases. That is TOO FEW to separate two models,")
    print("    and the run-to-run spread above proves it. Before any of this goes in")
    print("    front of a customer or an investor: expand to 100+ hard cases and")
    print("    report a confidence interval, not a point estimate.")
    print()

    if mean_p >= 0.90 and worst_f <= 0.10:
        print("    -> Strong enough to show a compliance officer, stated as")
        print("       'flags for human review' — NEVER 'guarantees truth'.")
    elif mean_p >= 0.75:
        print("    -> At published state of the art. Shippable as a review aid.")
        print(f"       But worst-case false-alarm was {worst_f:.0%} — that is the number")
        print("       that burns trust, and it is the one to drive down next.")
    else:
        print("    -> NOT SHIPPABLE. Fix before a demo: a fine-tuned checker")
        print("       (MiniCheck-class) or a stronger verifier model.")
    print()
    return 0 if mean_p >= 0.75 else 1


if __name__ == "__main__":
    sys.exit(main())
