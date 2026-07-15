"""PII protection: anonymize -> call the model -> re-hydrate locally.

The mechanic matters. We do NOT strip sensitive data, because very often the data
IS the question ("why was John Smith's wire declined?"). Stripping it produces a
useless answer and the employee just retries in ChatGPT, which is the exact
behaviour we exist to prevent. Instead:

    "Customer John Smith, acct 4471209, disputed a $12,400 wire"
        -> "Customer <PERSON_1>, acct <US_BANK_NUMBER_1>, disputed a $12,400 wire"
        -> [the model reasons over placeholders and never sees a real identifier]
        -> re-hydrated here, on our side, before the human reads it.

The employee gets a fully useful answer and never had to think about it. The safe
path is the easy path — which is why this system does not need to punish anyone.

WHAT LEAVES: placeholders.
WHAT IS LOGGED: entity types and counts. Never the values.
WHAT IS PERSISTED: nothing. The mapping lives for one request and dies.

Known limit, and it must not be papered over: tokenization protects IDENTIFIERS,
not SEMANTICS. If the sensitive thing is the meaning — an unannounced acquisition,
unreleased earnings — swapping names out protects nothing. That case needs a
private model or a refusal, which is a policy decision, not a redaction one.
"""
import re
from collections import Counter

from presidio_analyzer import AnalyzerEngine

# Entities we act on. Deliberately a closed list: Presidio will happily surface
# URL and DATE_TIME, and redacting those wrecks the answer for no privacy gain.
ENTITIES = [
    "PERSON",
    "EMAIL_ADDRESS",
    "PHONE_NUMBER",
    "CREDIT_CARD",
    "US_SSN",
    "US_BANK_NUMBER",
    "IBAN_CODE",
    "US_PASSPORT",
    "IP_ADDRESS",
    "LOCATION",
]

# Below this, Presidio's guesses are noise — it will label an 8-digit string a
# driver's licence at score 0.01. A false redaction silently corrupts the question,
# which is worse than a missed one: the model then answers a question nobody asked.
SCORE_THRESHOLD = 0.4

_analyzer = None


def _engine() -> AnalyzerEngine:
    global _analyzer
    if _analyzer is None:
        _analyzer = AnalyzerEngine()
    return _analyzer


class Redaction:
    """The result of redacting one text. `mapping` never leaves this process."""

    def __init__(self, text: str, mapping: dict[str, str], found: list[dict]):
        self.text = text            # safe to send upstream
        self.mapping = mapping      # {"<PERSON_1>": "John Smith"} — in memory only
        self.found = found          # [{"entity": "PERSON", "count": 2}] — safe to log

    @property
    def any(self) -> bool:
        return bool(self.mapping)


def redact(text: str) -> Redaction:
    """Replace detected PII with stable placeholders. Returns a Redaction."""
    results = [
        r for r in _engine().analyze(text=text, language="en", entities=ENTITIES)
        if r.score >= SCORE_THRESHOLD
    ]
    if not results:
        return Redaction(text, {}, [])

    # Presidio can return overlapping spans (a PERSON inside a LOCATION). Keep the
    # highest-scoring span for any overlap, else placeholders nest and re-hydration
    # produces garbage.
    results.sort(key=lambda r: (-r.score, r.start))
    kept: list = []
    for r in results:
        if not any(r.start < k.end and k.start < r.end for k in kept):
            kept.append(r)

    # One placeholder per distinct value, so the same person mentioned twice reads
    # as the same person to the model.
    mapping: dict[str, str] = {}
    by_value: dict[tuple[str, str], str] = {}
    counters: Counter = Counter()

    for r in sorted(kept, key=lambda r: r.start):
        value = text[r.start:r.end]
        key = (r.entity_type, value)
        if key not in by_value:
            counters[r.entity_type] += 1
            token = f"<{r.entity_type}_{counters[r.entity_type]}>"
            by_value[key] = token
            mapping[token] = value

    # Replace right-to-left so earlier offsets stay valid.
    out = text
    for r in sorted(kept, key=lambda r: r.start, reverse=True):
        token = by_value[(r.entity_type, text[r.start:r.end])]
        out = out[:r.start] + token + out[r.end:]

    found = [{"entity": e, "count": c} for e, c in sorted(counters.items())]
    return Redaction(out, mapping, found)


def rehydrate(text: str, mapping: dict[str, str]) -> str:
    """Put the real values back. Runs on our side, after the model has answered."""
    if not mapping:
        return text
    # Longest token first: <PERSON_10> must not be clobbered by <PERSON_1>.
    for token in sorted(mapping, key=len, reverse=True):
        text = text.replace(token, mapping[token])
    return text


def strip_placeholders(text: str) -> str:
    """Remove any placeholder the model echoed but we have no mapping for.

    Defensive: a model that invents <PERSON_7> must not leave a dangling token in
    something a human reads and trusts.
    """
    return re.sub(r"<[A-Z_]+_\d+>", "[redacted]", text)
