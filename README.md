# Autonomous AI Product & Engineering Agent

## Project Overview

The Autonomous AI Product & Engineering Agent is a platform built to simplify the way business and engineering teams handle requests.

In a typical organisation, teams often report problems without providing enough information for developers to investigate them. Some requests require clarification, while others need technical investigation or input from the product team.

This project aims to reduce that manual effort by using an AI-powered workflow that understands incoming requests, gathers the required information, determines the type of issue and helps move it towards resolution.

The application brings together request management, bug investigation, PRD generation, approvals, engineering tickets, conflict handling and failure recovery in one place.

## 1. Key Features

- **Requirement Gathering:** Understands user requests and asks relevant follow-up questions whenever important information is missing.
- **Request Classification:** Identifies whether a request is related to a bug, new feature, enhancement, configuration issue or duplicate.
- **Bug Investigation:** Uses the available information and supplied evidence to explore possible causes of technical issues.
- **PRD Generation:** Converts product requirements into structured documents containing the problem, affected users, requirements, acceptance criteria and success metrics.
- **Approval Management:** Allows reviewers to approve or reject PRDs before engineering tickets are created.
- **Ticket Management:** Supports ticket creation, ownership assignment and status updates.
- **Conflict Handling:** Stores conflicting stakeholder requirements separately so that an agreed decision is not overwritten.
- **Failure Recovery:** Records failed tests, tracks retry attempts and escalates unresolved issues.
- **Knowledge Management:** Provides a searchable knowledge base and supports feedback from users.
- **Audit History:** Keeps a record of important actions and decisions made during the workflow.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Backend | FastAPI |
| Database | SQLite |
| API Documentation | Swagger UI |
| Testing | Pytest |
| LLM Integration | OpenAI-compatible Chat Completions API |

SQLite is used to maintain application data and workflow state. The LLM integration is optional; the application can also run in deterministic local mode.

## 3. Project Structure

```text
autonomous_product_engineering_agent/
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── agent/
│   ├── __init__.py
│   ├── api.py
│   └── core.py
│
├── tests/
│   ├── test_core.py
│   ├── run_evaluation.py
│   └── evaluation_cases.json
│
├── sandbox/
│   └── collection_demo/
│       ├── app.py
│       ├── buggy_test.py
│       ├── fixed_app.py
│       ├── verify_fix.py
│       └── README.md
│
└── docs/
    ├── ARCHITECTURE.md
    ├── DECISION_LOG.md
    ├── DEMO_SCRIPT.md
    └── EVALUATION_RESULTS.md
```

## 4. Installation and Setup

Follow these steps to run the project locally on Windows.

### Prerequisites

- Python 3.11 or later
- Git
- Visual Studio Code (recommended)

### Step 1: Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/autonomous-ai-product-engineering-agent.git
```

Move into the project directory:

```bash
cd autonomous-ai-product-engineering-agent
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

```bash
.venv\Scripts\activate
```

### Step 3: Install the required packages

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Set up environment variables

Create your local environment file:

```bash
copy .env.example .env
```

The application can use an optional OpenAI-compatible LLM endpoint.

### Step 5: Run the frontend

```bash
streamlit run app.py
```

Once the application starts, open:

http://localhost:8501

### Step 6: Start the backend

Open another terminal, activate the virtual environment and run:

```bash
uvicorn agent.api:app --reload
```

The backend provides the following endpoints:

- API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

## 5. Optional LLM Configuration

An external LLM can be configured through an OpenAI-compatible chat-completions endpoint.

Add the following settings to your `.env` file:

```env
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=your_api_key
LLM_MODEL=your_model_name
```

The application does not require these credentials to run. Without them, it uses deterministic local logic.

In local mode, the application does not pretend to access external company systems or private data.

## 6. How the Application Works

The application is organised around the following workflow:

1. **New Request:** A user describes a business or technical problem in their own words.
2. **Requirement Gathering:** The agent identifies missing details and asks relevant questions.
3. **Request Inbox:** The conversation, request details and current status can be reviewed.
4. **Classification:** The request is assigned an appropriate category and workflow.
5. **Bug Investigation:** For technical issues, the system reviews supplied evidence and suggests possible root causes.
6. **Product Workspace:** Feature requests can be developed into structured PRDs.
7. **Approvals:** A reviewer can approve or reject a submitted PRD.
8. **Engineering Tickets:** An approved requirement can be converted into an engineering ticket.
9. **Ticket Management:** The ticket owner and status can be updated.
10. **Knowledge Base:** Organisational information can be added and searched.
11. **Conflict & Failure Handling:** Conflicting requirements and failed test attempts can be recorded and reviewed.
12. **Evaluation & Audit:** The application provides access to evaluation results and recorded workflow events.

## 7. User Roles

The application provides five demonstration roles:

| Role | Main responsibilities |
|---|---|
| Requester | Submit requests, answer questions and provide feedback |
| Product | Review requirements, generate PRDs and request approvals |
| Engineer | Investigate bugs, update tickets and record failed tests |
| Reviewer | Approve or reject requests |
| Admin | Access all role-gated demonstration operations |

**Note:** These roles are intended for demonstrating the workflow. The current role selector is not a production authentication system. A real deployment would require identity-backed authentication, such as SSO/JWT, along with server-side role-based access control.

## 8. Mandatory Assignment Scenarios

The application includes the five demonstration scenarios specified in the assignment.

### Scenario 1: Ambiguous Bug

**Test input:**

```text
The collection dashboard is showing incorrect numbers.
```

**Expected behaviour:**

- Recognise that the request may be a bug.
- Ask what the expected and actual results are.
- Find out when the issue started.
- Request reproduction steps or technical evidence.
- Investigate possible root causes before deciding what should happen next.

### Scenario 2: Ambiguous Requirement

**Test input:**

```text
We need AI to improve agent productivity.
```

**Expected behaviour:**

- Understand the actual business problem.
- Identify the users affected by it.
- Gather information about the business impact.
- Explore possible solutions.
- Generate a structured PRD with acceptance criteria and measurable success metrics.

### Scenario 3: Incorrect Initial Classification

**Test input:**

```text
The system is not allowing agents to call customers after 7 PM. Please fix this.
```

**Expected behaviour:**

The system should not immediately assume that this is a software bug.

It should investigate whether the restriction is caused by:

- An actual software bug.
- An intentional compliance or business policy.
- An incorrect configuration.

It should also reconsider its initial classification when the user provides additional information. An intentional restriction should not be removed simply because someone reports it as a problem.

### Scenario 4: Conflicting Information

Two stakeholders provide different requirements for the same feature.

**Demonstration:**

- Sales Team wants the collection dashboard to refresh every 5 minutes.
- Operations Team wants it to refresh every 30 minutes.

**Expected behaviour:**

- Keep both statements in the system.
- Record who provided each requirement.
- Identify the person responsible for making the final decision.
- Keep the conflict unresolved until a decision is made.

The system should not silently replace one stakeholder's requirement with the other's.

### Scenario 5: Failed Autonomous Resolution

The AI proposes a bug fix, but the regression tests fail.

**Expected behaviour:**

- Save the failed test results.
- Reconsider the original root-cause assumptions.
- Track retry attempts.
- Attempt recovery within the configured retry limit.
- Escalate the issue if it remains unresolved.

## 9. Sample Bug Investigation Sandbox

A small collection dashboard application is included to demonstrate how a bug can be reproduced and how a candidate fix can be verified.

The files are located in:

```text
sandbox/collection_demo/
```

### Reproduce the issue

```bash
python buggy_test.py
```

This test is expected to fail and demonstrate the aggregation defect.

### Verify the candidate fix

```bash
python verify_fix.py
```

This checks the candidate implementation.

The sandbox uses synthetic data. Its candidate fix assumes a particular rule for which transaction statuses should count towards collections. That business rule would need to be confirmed before using a similar fix in a real application.

## 10. Testing and Evaluation

The project includes automated tests to check the main application workflows.

Run the tests using:

```bash
pytest -q
```

The test suite covers:

- Request classification
- Contextual clarification
- Context persistence
- PRD updates
- Duplicate handling
- Approval workflows
- Ticket creation and idempotency
- Stakeholder conflict handling
- Failed-test escalation
- Evidence-based investigation
- Knowledge feedback
- API role checks

A separate classification evaluation dataset and runner are also included.

Run the evaluation using:

```bash
python tests/run_evaluation.py
```

The evaluation methodology and results are documented in:

```text
docs/EVALUATION_RESULTS.md
```

## 11. Assignment Requirement Coverage

The following table shows how the main assignment requirements are addressed in the current implementation.

| Assignment Requirement | Current Implementation |
|---|---|
| Intelligent Requirement Gathering | Contextual questions, stored answers and question de-duplication |
| Intelligent Classification | Bug, feature, enhancement, configuration, duplicate and clarification |
| Autonomous Bug Resolution | Evidence collection, root-cause hypotheses and sample bug verification |
| Product Requirement Management | Context-aware PRDs, alternatives, edge cases and acceptance criteria |
| Stakeholder Approval | PRD approval and rejection workflow |
| Ownership and Follow-ups | Ticket ownership, status tracking and request history |
| Knowledge and Continuous Learning | Searchable knowledge and stored human corrections |
| Context Management | SQLite persistence |
| Dynamic Decision-Making | Contextual follow-ups and evidence-based workflow routing |
| Human-in-the-Loop | Approval workflow |
| Role-Based Access Control | Role-gated demonstration UI and API |
| Observability and Auditability | Recorded request and workflow events |
| Failure Recovery | Failed-test records, retry tracking and escalation |
| AI Evaluation | Classification evaluation dataset and automated tests |

## 12. Safety and Current Limitations

The current implementation has some limitations that are important to understand:

- The application does not make unauthorised changes to production systems.
- Bug investigation uses supplied logs and a read-only inventory of repository file names.
- It does not connect to private company databases, APIs or telemetry.
- The sample sandbox uses synthetic data and is not a general-purpose secure code execution environment.
- Automated GitHub pull request creation and general-purpose code patching are not integrated.
- Docker-based worker isolation is not implemented.
- Production-grade SSO/JWT authentication is not implemented.
- Email, WhatsApp notifications and background scheduling are not integrated.
- Knowledge retrieval currently uses lexical search rather than vector-based RAG.
- Follow-ups are recorded in application state, but there is no background notification scheduler.
- LLM-generated outputs are advisory and require evaluation.

These limitations are documented to make the boundary between the implemented workflows and external integrations clear.

## 13. Project Documentation

The `docs/` directory contains additional information about the implementation:

| File | Contents |
|---|---|
| `ARCHITECTURE.md` | Application architecture and component design |
| `DECISION_LOG.md` | Design choices and the reasoning behind them |
| `DEMO_SCRIPT.md` | Steps for demonstrating the application |
| `EVALUATION_RESULTS.md` | Testing methodology and evaluation results |

## 14. Implementation Summary

The current application brings the main product and engineering workflows into one place. Users can submit requests, provide additional context, review classifications, investigate technical issues, generate and approve PRDs, manage engineering tickets and handle conflicting requirements or failed resolutions.

The implementation also includes automated tests, a sample bug investigation sandbox and documentation of the decisions and limitations.

External company-system integrations, production authentication, automated GitHub pull requests and production deployment controls are outside the current implementation.