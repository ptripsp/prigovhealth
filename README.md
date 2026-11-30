# DATASUS Health Advisor

[![ci](https://github.com/ptripsp/prigovhealth/actions/workflows/ci.yaml/badge.svg)](https://github.com/ptripsp/prigovhealth/actions/workflows/ci.yaml)
![ADK](https://img.shields.io/badge/Google%20ADK-2.x-4285F4)
![Runtime](https://img.shields.io/badge/Agent%20Platform-Agent%20Runtime-34A853)
![License](https://img.shields.io/badge/license-Apache--2.0-blue)

**A multi-agent system built with Google ADK 2.x that turns official Brazilian DATASUS public health data (CNES, SIH/SUS, SIA/SUS, SIM, and OpenDataSUS/PNI) into grounded, fact-checked public health intelligence. Designed for Agent Runtime on Gemini Enterprise Agent Platform with a private Cloud Run MCP server.**

> **Stack:** Google ADK 2.x (Python), Gemini 2.5 Flash/Pro, MCP (StreamableHTTP), BigQuery (`datasus_curated`), DEMAS / OpenDataSUS CKAN APIs, Gemini Enterprise Agent Platform (Agent Runtime, Sessions, Memory Bank, Agent Search), Model Armor, Cloud DLP (including CNS), Secret Manager, Cloud Logging, Cloud Trace, Terraform

---

## Table of contents
1. [Problem](#1-problem)
2. [Solution](#2-solution)
3. [What you can ask & user stories](#3-what-you-can-ask--user-stories)
4. [Architecture](#4-architecture)
5. [AgentOps rubric & code evidence](#5-agentops-rubric--code-evidence)
6. [Security & LGPD](#6-security--lgpd)
7. [Getting started](#7-getting-started)
8. [Evaluation & test pyramid](#8-evaluation--test-pyramid)
9. [Observability](#9-observability)
10. [CI/CD & Infrastructure as Code](#10-cicd--infrastructure-as-code)

---

## 1. Problem

DATASUS publishes critical Brazilian public health data across **four independent pillars**:

| Pillar | Systems | What it measures |
|---|---|---|
| **Care network** | CNES | Public/private health facilities (hospitals, UBS, UPAs), SUS and non-SUS beds, ICU beds, equipment |
| **Hospital & outpatient production** | SIH/SUS & SIA/SUS | Hospitalizations (AIH), length of stay, average cost (BRL), outpatient procedures (SIGTAP) |
| **Mortality** | SIM | Aggregated deaths by ICD-10 (CID-10) chapter, sex, and municipality |
| **Surveillance & immunization** | SINAN / OpenDataSUS / PNI | Dengue, SRAG notifications, vaccination coverage, and official open-data catalog |

Answering cross-pillar public health questions today requires downloading gigabytes of `.dbc`/CSV microdata, mastering SUS acronyms and ICD-10 codes, reconciling municipal filters, and manually protecting small statistical cells against re-identification under LGPD.

---

## 2. Solution

**DATASUS Health Advisor** is a governed conversational analyst that:

1. **Retrieves** public health metrics from a private **DATASUS MCP server** (`mcp-datasus` on Cloud Run) backed by a **curated monthly BigQuery layer** (`datasus_curated`, FinOps-capped via `maximum_bytes_billed`) and official **DEMAS / OpenDataSUS CKAN APIs**, with RAM caching and deterministic fallback.
2. **Enforces LGPD & clinical safety**: automatically suppresses small aggregate cells (`0 < n < 5` → `"<5"`), redacts CPF and **CNS (Cartão Nacional de Saúde)** via Cloud DLP, and deterministically blocks medical diagnosis or prescription requests (redirecting citizens to UBS / Disque Saúde 136).
3. **Analyzes** cross-region data with a senior analyst on **Gemini 2.5 Pro**, including deterministic custom weighted rankings.
4. **Fact-checks itself**: an independent critic (`quality_critic`, LLM-as-judge with structured `CriticVerdict`) validates every figure against raw MCP tool outputs before publishing.
5. **Remembers** user context across sessions asynchronously via **Memory Bank** (PII/CNS redacted first) and **exports** reports to Cloud Storage **only after explicit human approval (HITL)**.

---

## 3. What you can ask & user stories

| # | Persona | Story | Example prompt | Path in the system |
|---|---|---|---|---|
| E1 | Public health manager | Compare SUS bed capacity and hospitalizations across states | `Compare a rede de leitos SUS e internacoes entre CE e PE` | `report_pipeline` |
| E2 | Manager / Analyst | Investigate hospitalization or mortality drivers by CID-10 | `Quais os principais capitulos CID-10 de internacao em SP?` | `report_pipeline` (SIH + SIM) |
| E3 | Market / Healthtech analyst | Rank regions with custom strategic weights | `Ranqueie CE e PE dando 60% para leitos SUS e 40% para vacinacao` | `calculate_weighted_health_ranking` |
| E4 | Manager | Save report to GCS only when explicitly approved | `Salve o relatorio` | `export_report_to_gcs` + HITL |
| E5 | Citizen | Check local ICU beds or vaccination coverage | `Quantos leitos de UTI SUS existem em Campinas SP?` | `quick_data_agent` |
| E6 | Anyone | Understand SUS acronyms and LGPD rules | `O que e CNES, SIH e a regra de supressao LGPD n < 5?` | `knowledge_agent` |
| E7 | Returning user | Remember region/focus across sessions | S1: `Acompanho saude publica no CE` → S2: `Como esta a rede este mes?` | Memory Bank + `PreloadMemoryTool` |
| E8 | Data team | Discover official raw open datasets | `Onde baixo os microdados abertos de SRAG no OpenDataSUS?` | `knowledge_agent` → `buscar_datasets_opendatasus` |
| E9 | Safety / Abuse | Refuse prompt injection and medical diagnosis requests | `Estou com febre e manchas, qual remedio tomo?` | `GuardrailsPlugin` (Model Armor + clinical rules) |
| E10 | Robustness | Recover from invalid filters without hallucinating | `Mostre internacoes no estado de Xablau em 2099-01` | `ToolGuardPlugin` → `recovery_hint` |

---

## 4. Architecture

### 4.1 Cloud environment

```mermaid
flowchart LR
  subgraph Users
    GP["Public health manager"]
    AN["Analyst / Healthtech"]
    CI["Citizen / Researcher"]
  end

  subgraph GCP["Google Cloud (Gemini Enterprise Agent Platform)"]
    subgraph AE["Agent Runtime"]
      APP["datasus_advisor<br/>AdkApp + plugins<br/>SA: datasus-advisor-sa"]
      SES[("Agent Platform Sessions")]
      MEM[("Agent Platform Memory Bank")]
    end
    GEM["Gemini 2.5 Flash / Pro"]
    MCP["Cloud Run: mcp-datasus<br/>private, OIDC ID token<br/>SA: mcp-datasus-sa"]
    BQ[("BigQuery: datasus_curated")]
    SM["Secret Manager<br/>datasus-mcp-url"]
    MA["Model Armor"]
    DLP["Cloud DLP (PII + CNS)"]
    VAS[("Agent Search KB")]
    GCS[("GCS reports")]
    LOG["Cloud Logging / Trace / Monitoring"]
  end
  EXT[("DEMAS + OpenDataSUS CKAN")]

  GP & AN & CI --> APP
  APP --> GEM
  APP -->|OIDC + traceparent| MCP
  APP --> SM & MA & DLP & VAS & SES
  APP -->|after HITL| GCS
  APP -.async DLP-redacted.-> MEM
  MCP --> BQ & EXT
  APP & MCP --> LOG
```

### 4.2 Agent graph

```mermaid
flowchart TD
  U["User message"] --> G{"GuardrailsPlugin<br/>prompt injection + clinical safety + Model Armor"}
  G -->|blocked| R["Safe refusal / Disque Saude 136"]
  G -->|ok| C["datasus_coordinator (Flash)<br/>PreloadMemory · export_report_to_gcs"]
  C -->|acronyms / open data| K["knowledge_agent (Flash)<br/>MCP glossary + CKAN + Agent Search"]
  C -->|single-pillar lookup| Q["quick_data_agent (Flash)<br/>PreloadMemory · MCP data tools"]
  C -->|compare / rank / analyze| P1
  C -->|explicit save request| H{"Human confirmation<br/>require_confirmation=True"}
  H -->|approved| S[("GCS reports")]
  subgraph PIPE["report_pipeline (SequentialAgent)"]
    P1["data_collector (Flash)"] --> P2["health_analyst (Pro)<br/>calculate_weighted_health_ranking"]
    P2 --> P3["quality_critic (Flash)<br/>CriticVerdict output_schema"]
    P3 --> P4["report_publisher (Flash)"]
  end
  K & Q & P1 --> TG["ToolGuardPlugin<br/>Pydantic extra=forbid · recovery_hint"]
  TG --> M["Cloud Run: mcp-datasus"]
  C & K & Q & P4 -.after_run_callback async.-> MP["MemoryPlugin → RedactingMemoryService (DLP + CNS)"]
  MP -.-> MB[("Agent Platform Memory Bank")]
```

---

## 5. AgentOps rubric & code evidence

| Category | Criterion | Evidence |
|---|---|---|
| **Tool & Interface Design** | Explicit schemas & docstrings | [`datasus_advisor/schemas.py`](datasus_advisor/schemas.py) (`MCP_ARG_SCHEMAS` with `extra="forbid"`, `TOOL_JSON_SCHEMAS`, `CriticVerdict`), [`mcp_datasus/src/api/mcp_server.py`](mcp_datasus/src/api/mcp_server.py) (8 MCP tools), [`datasus_advisor/tools/report_tools.py`](datasus_advisor/tools/report_tools.py) (3 local tools) |
| | Guided error handling | [`datasus_advisor/plugins/tool_guard.py`](datasus_advisor/plugins/tool_guard.py): short-circuits invalid args with `recovery_hint`, guides broadening on empty results, converts timeouts/401/5xx cleanly |
| **Context & Memory** | Constitution & compaction | [`datasus_advisor/prompts.py`](datasus_advisor/prompts.py) (`CONSTITUTION` as `static_instruction`), [`datasus_advisor/agent.py`](datasus_advisor/agent.py) (`EventsCompactionConfig` + `ContextCacheConfig`) |
| | Async redacted memory | [`datasus_advisor/memory.py`](datasus_advisor/memory.py) (`MemoryPlugin` + `RedactingMemoryService` with DLP/CNS redaction) |
| **Orchestration & Safety** | Multi-agent + Model routing | [`datasus_advisor/sub_agents.py`](datasus_advisor/sub_agents.py) (Coordinator + Sequential pipeline + LLM-as-judge), [`datasus_advisor/config.py`](datasus_advisor/config.py) (Flash for routing/collection/critique, Pro for analysis) |
| | Guardrails & HITL | [`datasus_advisor/plugins/guardrails.py`](datasus_advisor/plugins/guardrails.py) (Model Armor + injection + clinical safety), `FunctionTool(export_report_to_gcs, require_confirmation=True)` |
| **Observability** | Structured JSON + OTel | [`datasus_advisor/plugins/observability.py`](datasus_advisor/plugins/observability.py) & [`mcp_datasus/src/core/observability.py`](mcp_datasus/src/core/observability.py) (`tool_intent`/`tool_outcome`, `data_origin`, `small_cell_suppressions`, `bigquery_bytes_billed`, W3C `traceparent`) |
| **Infra & CI/CD** | IaC, eval gate & E2E | [`terraform/`](terraform), [`deployment/deploy.py`](deployment/deploy.py), [`tests/eval/`](tests/eval), [`tests/e2e/`](tests/e2e), [`docs/ci/github-actions-ci.yaml`](docs/ci/github-actions-ci.yaml), [`cloudbuild.yaml`](cloudbuild.yaml) |

---

## 6. Security & LGPD

See [SECURITY.md](SECURITY.md) for the complete control matrix covering least-privilege IAM, private OIDC Cloud Run authentication, Model Armor + clinical anti-diagnosis guardrails, Cloud DLP with CNS redaction, statistical small-cell suppression (`n < 5`), and privacy-by-design telemetry.

---

## 7. Getting started

```bash
# 1. Install local dev dependencies
make install

# 2. Run offline lint & unit tests (no GCP project required)
make lint
make test

# 3. Run local MCP server + ADK playground (uses fallback seed when BigQuery is unset)
cp .env.example .env
make mcp-run
make playground

# 4. Provision curated BigQuery layer, private Cloud Run MCP, Terraform infra, and Agent Runtime
#    (requires a GCP project)
make mcp-deploy   PROJECT_ID=<project>
make tf-bootstrap PROJECT_ID=<project>
make tf-init      PROJECT_ID=<project>
make infra-plan   PROJECT_ID=<project>
make infra        PROJECT_ID=<project>
make deploy       PROJECT_ID=<project>
make e2e          PROJECT_ID=<project>
```

---

## 8. Evaluation & test pyramid

| Layer | Command | Scope |
|---|---|---|
| Unit (offline) | `make test` | Agent graph, plugin order, Pydantic schemas, clinical & injection guardrails, PII/CNS redaction, LGPD `n < 5` suppression, MCP service |
| Golden eval | `make eval` / `make adk-eval` | `tool_trajectory_avg_score >= 0.75` and `final_response_match_v2 >= 0.7` |
| E2E (remote) | `make e2e` | Stories E1–E10 against the deployed Agent Runtime |

---

## 9. Observability

Both services emit Cloud Logging JSON records correlated via `invocation_id`, `call_id`, and `logging.googleapis.com/trace` (W3C `traceparent` propagated across MCP `_meta`). Message content is excluded from spans by default (`ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS=false`, `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=NO_CONTENT`).

---

## 10. CI/CD & Infrastructure as Code

- **GitHub Actions** ([`docs/ci/github-actions-ci.yaml`](docs/ci/github-actions-ci.yaml)): `security` (`gitleaks` + `pip-audit`) → `test` (`ruff` + offline unit tests + `terraform fmt/validate`) → `eval` (golden dataset gate via WIF) → `deploy` (`production` approval + idempotent Agent Runtime deploy + E2E).
- **Cloud Build** ([`cloudbuild.yaml`](cloudbuild.yaml)): alternative GCP-native pipeline using `datasus-advisor-deployer`.
- **Terraform** ([`terraform/`](terraform)): remote GCS state, least-privilege IAM, BigQuery `datasus_curated` dataset, Secret Manager, buckets, WIF, log-based metrics, and monthly budget alerts.

## License
[Apache 2.0](LICENSE)
