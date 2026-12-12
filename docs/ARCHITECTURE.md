# Architecture and design

```mermaid
flowchart TD
  U[Business / Operations user] --> UI[Streamlit UI]
  UI --> CORE[Agent service layer]
  API[FastAPI REST API] --> CORE
  CORE --> CL[Intent classifier]
  CORE --> RG[Contextual requirement gatherer]
  CORE --> BI[Evidence-based bug investigator]
  CORE --> PM[PRD generator]
  CORE --> WF[Approval and ticket workflow]
  CORE --> KB[Knowledge retrieval]
  CORE --> DB[(SQLite persistent store)]
  CORE --> LLM[Optional OpenAI-compatible LLM]
  CORE --> AUD[Audit events]
  BI --> SB[Local synthetic bug sandbox]
```

## Components

- `app.py`: Streamlit user interface and demo-role workspace.
- `agent/api.py`: FastAPI endpoints with role checks and optional shared API key.
- `agent/core.py`: deterministic classifier, contextual questions, SQLite persistence, PRD, investigation, approvals, ticket state, knowledge and audit.
- `sandbox/collection_demo`: synthetic aggregation bug and candidate fix demonstration.
- `tests/`: unit/API tests and a 20-case classification evaluation set.

## Data model

- `requests`: request description, route, status, context, questions, PRD and investigation.
- `messages`: append-only conversation messages.
- `events`: audit history.
- `knowledge`: business rules, resolved bugs, docs and corrections.
- `approvals`: immutable payload hash plus reviewer decision.
- `tickets`: one ticket per request, with owner and status.
- `feedback`: requester rating and corrections.

SQLite is suitable for a local assignment demonstration. Production deployment should use managed PostgreSQL, migrations, backups and encryption.

## Workflow

1. Intake and initial classification.
2. Contextual questions based on missing facts.
3. Save each answer in the request's persistent context and conversation.
4. Re-evaluate classification using original description plus confirmed facts; keep a classification history.
5. Bug/configuration route gathers supplied evidence and emits hypotheses, missing evidence and safe next steps.
6. Feature/enhancement route creates or refreshes a PRD from original description plus all confirmed context.
7. PRD approval is hash-bound; only an approved PRD can create an engineering ticket.
8. Ticket state and audit events persist.
9. Human corrections can be added to searchable knowledge.
10. Conflicts are stored as two separate stakeholder statements; failed attempts are retained and can escalate.

## Trust boundaries

The local demo does not connect to production systems, run arbitrary user code, write to production, merge a PR or deploy. The sample sandbox is a synthetic, local fixture only. A production implementation requires a dedicated isolated worker, scoped GitHub App credentials, SSO/JWT, durable queue, observability, rate limits, secrets management and a security review.
