# Decision log

| Decision | Considered | Chosen | Reason / trade-off |
|---|---|---|---|
| Classification | Auto-duplicate on text similarity vs candidate-only | Candidate-only | Similar requests can be different issues; a similarity score must not silently override the request intent. |
| 7 PM call restriction | Treat as bug vs policy/configuration first | Configuration pending policy validation | The mandatory scenario explicitly requires distinguishing defect from compliance restriction. |
| Requirement state | Replace PRD on each answer vs regenerate from all context | Preserve original description and append confirmed facts | Prevents previously agreed details from being lost. |
| PRD generation | Generic placeholder-only PRD vs context-aware deterministic draft | Build from all saved facts; label unknowns | Ensures explicit facts like users, fields and metrics appear in the draft. |
| Ticket creation | Allow duplicate tickets vs one ticket per request | Unique request_id and idempotent creation | Prevents duplicate engineering work. |
| Approval | Ticket before review vs approval gate | PRD approval required for feature tickets | Keeps stakeholder approval in the workflow. |
| Bug resolution safety | Execute arbitrary source code vs bounded synthetic fixture | Local sample bug/fix only | Demonstrates reproduction and validation without executing untrusted code. |
| LLM dependency | Require API key vs deterministic fallback | Optional OpenAI-compatible endpoint with fallback | Local demo remains runnable without paid credentials; fallback is rule-based, not represented as full reasoning. |
| Persistence | In-memory state vs SQLite | SQLite | State survives application restarts for the assignment demo. |

## Known trade-offs

- Classifier uses transparent rules with optional LLM fallback; unseen language still requires evaluation.
- Knowledge retrieval is lexical rather than vector-based.
- The sandbox is an example fixture, not a secure general-purpose autonomous patch runner.
- Demo roles are not identity-backed production RBAC.
