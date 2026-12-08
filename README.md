# AgentTrust


[![Website](https://img.shields.io/badge/Website-Explore_AgentTrust-14b8a6)](https://dharamdeep.github.io/agent-trust/)

**[Explore AgentTrust — Interactive Product Website](https://dharamdeep.github.io/agent-trust/)**

Explore the architecture, experiment with governance simulations and understand how AgentTrust controls autonomous AI execution — directly in your browser.


**Governance-first agentic AI — deterministic controls for probabilistic agents.**

AgentTrust is a local-first reference implementation for governing AI agent actions before execution. It demonstrates policy enforcement, tool authorization, human oversight, evidence validation and auditable decision-making using simulated enterprise workflows.

![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B)
![MCP](https://img.shields.io/badge/Integration-MCP-555555)
![Tests](https://img.shields.io/badge/tests-567%20passed-brightgreen)
![Coverage](https://img.shields.io/badge/statement%20coverage-99.49%25-brightgreen)

> Development prototype. All business data and payment operations are simulated. Do not connect this project to production financial or employee systems.

## Why AgentTrust?

An AI model can propose a valid tool call that is nevertheless unauthorized, outside the user's intended scope, or inconsistent with business policy. Prompt instructions alone are not a reliable enforcement mechanism.

AgentTrust separates AI-generated proposals from deterministic authorization and execution. For example, an invoice agent can retrieve an explicitly requested invoice, but a request to retrieve an unrelated invoice can be blocked even when the agent has permission to use the invoice tool.

## Capabilities

| Capability | Implementation |
| --- | --- |
| Agent authorization | Registered agent identities and action permissions |
| Policy enforcement | YAML-configured financial governance with allow, deny and approval-required outcomes |
| Human oversight | Persistent approval requests and review decisions |
| Auditability | SQLite governance decision logs and linked approval IDs |
| Local AI | Ollama with Qwen2.5 3B, structured outputs and native tool calling |
| Runtime controls | Tool argument validation, governed execution, duplicate detection and bounded agent iterations |
| Intent safeguards | Explicit record-ID scope validation and sequencing for supported conditional invoice objectives |
| Evidence grounding | Validated invoice evidence and deterministic completion for supported workflows |
| Conditional payments | Explicit authorization, provenance checks and simulated payment orchestration |
| MCP | Local stdio tool discovery and governed invocation of simulated business tools |
| Interfaces | FastAPI REST endpoints, Swagger and an eight-page Streamlit dashboard |

## Architecture

```mermaid
flowchart TD
    U[User] --> UI[Streamlit dashboard / REST client]
    UI --> API[FastAPI]
    API --> AR[Autonomous agent runner]
    AR <--> LLM[Local Ollama model]
    AR --> IV[Intent and runtime validation]
    IV --> GE[Governance interceptor]
    API --> PO[Conditional payment orchestration]
    PO --> EV[Evidence and provenance validation]
    EV --> GE
    API --> MC[Governed MCP client]
    MC --> GE
    GE --> P[Agent permissions and policy engine]
    P --> A[(SQLite audit and approval records)]
    P -->|ALLOW| X[Governed execution / MCP invocation]
    P -->|DENY| B[Block execution]
    P -->|APPROVAL_REQUIRED| H[Human review]
    H --> A
    X --> T[Simulated business tools]
    T --> R[Execution results]
    R --> AR
```

Conceptual view of the runtime. The policy-only evaluation endpoints also record governance decisions without executing business tools. Human review records a decision; it does not automatically resume a payment.

### Key design principles

- The LLM proposes actions; deterministic code evaluates permissions and policies.
- Untrusted tool arguments are validated before invocation.
- Governance decisions and approval requests are traceable through persistent IDs.
- For supported invoice objectives, execution evidence determines completion and the final summary.
- Runtime limits bound autonomous execution; the autonomous runner is read-only.
- Simulated payment orchestration is separate from unrestricted autonomous execution.

## Quick start

### Prerequisites

- Python 3.12 (the project's CI baseline; other versions may work)
- Git
- Ollama installed locally
- Enough local storage for the Qwen2.5 3B model

No AWS account, cloud LLM subscription or paid AI API is required for this local demonstration.

### 1. Clone and install

```bash
git clone https://github.com/Dharamdeep/agent-trust.git
cd agent-trust
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r requirements-dashboard.txt
python -m pip install -r requirements-dev.txt
```

The activation command above targets macOS/Linux. On Windows PowerShell use `.venv\Scripts\Activate.ps1`.

### 2. Start Ollama

Open the Ollama application, or start its local server if it is not already running.

```bash
ollama pull qwen2.5:3b
curl http://127.0.0.1:11434/api/tags
```

### 3. Start the backend

From the repository root, in a terminal with the virtual environment activated:

```bash
python -m uvicorn src.api.app:app --reload --port 8001
```

Swagger: http://127.0.0.1:8001/docs

### 4. Start the dashboard

In a separate terminal, from the repository root:

```bash
source .venv/bin/activate
PYTHONPATH=. python -m streamlit run dashboard/app.py
```

Dashboard: http://127.0.0.1:8501

Do not start a second backend or dashboard if one is already listening on its port. The local MCP demonstration manages its own server subprocess.

## Dashboard

| Page | Purpose |
| --- | --- |
| Overview | Governance metrics and activity |
| Policy Playground | Evaluate explicit action requests |
| AI Agent Playground | Convert natural-language instructions into governed proposals |
| Autonomous Agent Studio | Run bounded read-only workflows and inspect traces |
| Governed Payment Studio | Demonstrate conditional simulated payments and approval requirements |
| MCP Governance Studio | Discover local MCP tools and test governed invocation |
| Approval Centre | Review persistent human approval requests |
| Audit Explorer | Inspect governance decision history |

## Demonstration scenarios

### 1. Evidence-grounded autonomous retrieval

In Autonomous Agent Studio, enter:

```text
Retrieve invoice INV-1001 and summarize its details.
```

Expected: retrieve INV-1001 only and produce a verified invoice summary. If the model proposes an out-of-scope record, the runtime should block that proposal instead.

### 2. Conditional autonomous workflow

```text
Retrieve invoice INV-1001. If it is unpaid, retrieve INV-1002 and summarize both invoices.
```

Expected: retrieve the first invoice before conditionally retrieving the second. Try INV-1003 as the first invoice to demonstrate the already-paid branch. A model that proposes premature calls can be blocked.

### 3. Financial governance

The example financial policy evaluates proposed payments in INR. For the authorized demo invoice agent, a valid payment up to INR 100,000 is allowed; above INR 100,000 through INR 500,000 requires human approval; larger payments are denied. See `policies/finance_policy.yaml` for the authoritative configuration.

In Governed Payment Studio, select INV-1002 and explicitly authorize the conditional simulated payment. Inspect the evidence, financial decision and approval ID. Locate the same approval in Approval Centre. No real funds are transferred.

### 4. Governed MCP invocation

In MCP Governance Studio, discover the available tools and run the authorized invoice retrieval scenario. Then attempt unauthorized employee retrieval. The governed client should prevent the unauthorized invocation.

## REST API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Health check |
| POST | `/evaluate` | Deterministic policy evaluation |
| POST | `/ai/evaluate` | Natural-language action proposal and governance evaluation |
| GET | `/audit` | Audit history |
| GET | `/approvals` | Approval history |
| POST | `/approvals/{approval_id}/review` | Record human review |
| POST | `/agents/run` | Bounded autonomous workflow |
| POST | `/payments/conditional` | Conditional simulated payment workflow |
| GET | `/mcp/tools` | Discover MCP tools |
| POST | `/mcp/execute` | Governed MCP invocation |

Example policy-only evaluation:

```bash
curl -X POST http://127.0.0.1:8001/evaluate \
  -H 'Content-Type: application/json' \
  -d '{"agent_id":"invoice_agent","action":"release_payment","amount":250000}'
```

Expected governance decision: `APPROVAL_REQUIRED`, with audit and approval identifiers. Consult Swagger for actual request and response schemas.

## Repository structure

```text
agent-trust/
├── src/
│   ├── api/                 # FastAPI routes and schemas
│   ├── llm/                 # Ollama providers and proposal validation
│   ├── runtime/             # Agent runner, intent, evidence and execution
│   ├── tools/               # Registry and simulated business tools
│   ├── mcp_integration/     # Local MCP server and governed client
│   ├── policy_engine.py
│   ├── agent_registry.py
│   ├── audit_logger.py
│   ├── approval_manager.py
│   └── database.py
├── policies/                # Financial policy configuration
├── dashboard/               # Streamlit UI and API client
├── examples/                # Command-line demonstrations
├── tests/                   # Automated tests
└── .github/workflows/        # Continuous integration
```

## Testing and quality

Recorded local development baseline (1 December 2026): **567 passed, zero failures, two warnings, 99.49% statement coverage**. Coverage is measured over `src` and `dashboard.analytics`, not every frontend module. Automated UI and mocked model tests supplement backend testing; coverage is not a security certification or a guarantee of model accuracy.

```bash
python -m pytest tests/ -v --cov=src --cov=dashboard.analytics --cov-report=term-missing --cov-report=html --cov-fail-under=90
```

Open `htmlcov/index.html` to inspect the report. GitHub Actions runs the regression suite with a 90% minimum measured coverage gate.

## Limitations and security boundaries

- This is a local development reference implementation, not a production-ready security boundary.
- Payments, invoice records and employee records are simulated. Never use real financial or personal data in the demo.
- Demo agent identities and reviewer fields are not enterprise authentication or identity verification. Do not expose the API or dashboard to untrusted networks.
- Explicit record-ID checks are not general semantic intent enforcement. Negation, arbitrary conditional phrasing and unsupported objectives are not comprehensively handled; output grounding is limited to supported invoice workflows.
- The MCP integration governs calls through its designated client, not every possible route to an MCP server. MCP is local stdio and tool selection in the Studio is manual.
- Approval review does not automatically resume execution. Persistent audit records are not a full execution-history store or tamper-proof ledger.
- Execution traces can contain business data. Only synthetic examples should be shared.
- Model behavior is variable; supported requests can fail or be blocked rather than complete.

## Roadmap

Future enhancements may include enterprise identity and access management, broader intent validation, persistent run history, approval-bound resumption, remote MCP integration and multi-agent governance. They are outside the initial release scope.


## License

AgentTrust is released under the MIT License.
See [LICENSE](LICENSE) for details.

