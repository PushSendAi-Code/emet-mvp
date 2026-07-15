# IT Security Standard 3.1 — Approved AI Assistants
**Owner:** CISO · **Effective:** 2026-02-01 · **Classification:** Internal

## 3.1.1 Purpose
This standard defines which AI assistants are approved for use on bank systems and the
security controls that apply to each. It supports the Data Privacy Policy v6 and the AI
Acceptable Use Policy.

## 3.1.2 Approved Assistants
The following assistants are approved for internal and confidential data, subject to PII
redaction:

- **Claude (Anthropic)** — approved, enterprise agreement executed
- **GPT-4o (OpenAI)** — approved, enterprise agreement executed
- **Gemini (Google)** — approved, enterprise agreement executed
- **Llama (self-hosted)** — approved for all tiers including Restricted, as data does not
  leave the bank's network

## 3.1.3 Prohibited Assistants
- **Grok (xAI)** — not approved. No executed DPA and no enterprise data-handling commitment.
  Use with any bank data is prohibited.
- Any consumer-tier AI product accessed with a personal account is prohibited on bank devices.

## 3.1.4 Enforcement Controls
- All AI traffic must route through the governed gateway. Direct calls to model endpoints
  from employee devices are blocked at the network layer.
- Every request and response is logged with user, model, sources, and truth score, and is
  retained for audit for seven years.
- Answers must carry citations to their source documents. Uncited answers on Confidential
  data are policy violations.

## 3.1.5 Shadow AI
Use of an unapproved assistant is a security incident. The bank's official position is that
public AI tools are banned for bank data; this standard exists because that ban is only
enforceable if approved alternatives are available and monitored.
