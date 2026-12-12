# Short demo script (5–7 minutes)

1. **Intake / ambiguous bug**: submit `The collection dashboard is showing incorrect numbers.` Show follow-up questions. Answer with expected/actual amount, date range and affected users. Open Bug investigation and supply sanitized logs. Explain that hypotheses are not confirmed without source records.
2. **Ambiguous requirement**: submit `We need AI to improve agent productivity.` Answer who is affected, current workflow, baseline and target. Generate a PRD and point to confirmed facts and open questions.
3. **Classification challenge**: submit `The system is not allowing agents to call customers after 7 PM. Please fix this.` Show configuration classification and policy-validation questions; do not disable a restriction.
4. **Conflicting stakeholders**: in Conflict & failure handling, record Sales' 5-minute refresh and Operations' 30-minute refresh. Show both statements preserved and status `needs_decision`.
5. **Failed resolution**: record a failed test twice (with retry limit 2). Show escalation and preserved test output.
6. **Ownership / approval**: request PRD approval, switch to reviewer role, approve, then create one ticket. Show ticket owner/status and audit event.
7. **Knowledge**: add a business rule or correction, search for it, and explain lexical retrieval limitations.
8. **Sandbox**: from `sandbox/collection_demo`, run `python buggy_test.py` (expected to fail) and `python verify_fix.py` (expected to pass). State the assumption in the candidate fix.
