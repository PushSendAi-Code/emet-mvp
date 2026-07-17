# ADR-002 — Hierarchical, deterministic policy with parent-clamping

> Status: **accepted & implemented** (2026-07-16). See [[Authorization]].

## Context

Authorization must express who can use which models, tools, and RAG sources, plus daily limits
and feature flags — at four levels (Org/Dept/Team/User) with inheritance and "lower-level
overrides where appropriate." The existing access state was a global in-memory dict
(`policy.STATE`); the README said it "moves to Postgres the moment a second admin touches it."
Adding four editable levels raises an obvious hazard: a team admin using an "override" to grant
their team a model the organization forbade.

## Decision

A **deterministic, Postgres-backed Policy Engine** that resolves an **effective policy** by
folding Org → Dept → Team → User, under one invariant:

> **A child may only NARROW what its parent granted, never widen.**

- Allow-lists resolve by **intersection** down the chain; numeric limits by **minimum**;
  features by **AND**. "Override where appropriate" = *tighten*, the only direction that cannot
  privilege-escalate. Widening is done by editing the parent.
- **Deterministic, no LLM.** Kept entirely separate from the meaning-classifying LLM governor
  (`emet/governor.py`), which stays on the web path. Access control must be reproducible and
  auditable.
- **One writer.** `emet/authz/service.py` is the only code that mutates policy; the resolver
  reads it. The admin dashboard goes through the service, never around it.
- **Denials are evidence.** Every authorization block is written to the append-only log, stamped
  with the principal's org — preventive evidence, consistent with the product thesis.
- **Usage meter = the evidence log.** `usage_today()` counts from interactions, so there is no
  second source of truth for limits to drift against.

## Consequences

- ✅ Safe to expose four editable levels to admins; escalation-by-override is structurally
  impossible. Verified: a team's attempt to allow a non-parent model was clamped away.
- ✅ Reproducible decisions; the `resolved_from` trail shows which scopes contributed.
- ✅ Closes the in-memory `policy.STATE` drift risk for per-scope access.
- ⚠️ Widening for one team requires editing the parent (or a future explicit-`grant` delta).
  Accepted: safety over convenience for a compliance product.
- ⚠️ `sources_allow` is resolved and surfaced but not yet wired into retrieval filtering; the
  effective policy is recomputed per request (no cache yet). Both noted as pending.

## Alternatives rejected

- **Most-specific-wins (child replaces parent)** — the intuitive "override" model, rejected
  because it lets a child grant beyond its parent: a privilege-escalation vector in an
  access-control system.
- **A single flat policy per user** — no inheritance, unmanageable at org scale; every user edit
  would duplicate org intent.
- **Put authz in the LLM governor** — non-deterministic access control is unauditable; wrong tool
  for a control plane.
