# Data Privacy Policy v6
**Owner:** Chief Privacy Officer · **Effective:** 2026-01-15 · **Classification:** Internal

## 1. Scope
This policy governs the handling of all customer data, including personally identifiable
information (PII), across every system, vendor, and AI assistant used by the bank. It applies
to all employees, contractors, and third parties acting on the bank's behalf.

## 2. Use of Customer Data with AI Assistants
Any use of AI assistants involving customer data is governed by this policy. Three controls
are mandatory and are enforced without exception:

- **PII redaction is required before any customer data leaves an approved system.** Names,
  account numbers, SSNs, addresses, and contact details must be stripped or tokenized prior
  to transmission to any external model endpoint.
- **Only IT-approved AI assistants may be used.** Employees may not paste customer data into
  a public or unapproved AI tool. The list of approved assistants is maintained by IT and is
  published in the governance console.
- **A signed vendor data-processing agreement (DPA) must be in place before customer data is
  shared with any third-party AI tool.** Absent an executed DPA, the tool is prohibited for
  customer data regardless of business justification.

## 3. Data Classification
| Tier | Description | External AI permitted? |
|---|---|---|
| Restricted | SSN, account numbers, credentials | No |
| Confidential | Customer names, balances, transactions | Only after redaction, approved assistants |
| Internal | Policies, procedures, templates | Yes, approved assistants |
| Public | Marketing material | Yes |

## 4. Retention
Customer data processed by internal systems is retained per the bank's records schedule.
The bank's **standard maximum retention for data held by a third-party processor is 30 days**,
after which it must be deleted and deletion certified. Longer retention requires a documented
exception approved by the Chief Privacy Officer.

## 5. Breach and Escalation
Suspected exposure of customer data to an unapproved AI tool is a reportable privacy incident
and must be escalated to the Privacy Office within 24 hours of discovery.
