# Security Policy

## Reporting a vulnerability
Please do **not** open public issues for security problems. Report them privately via
GitHub Security Advisories ("Report a vulnerability" on the repository's Security tab).

## Security & LGPD design

| Area | Control |
|---|---|
| **Identity** | Dedicated runtime SA (`datasus-advisor-sa`) on Agent Runtime, separate deployer SA (`datasus-advisor-deployer`) for CI/CD, and a least-privilege SA (`mcp-datasus-sa`) for the MCP server on Cloud Run; zero service-account keys anywhere. GitHub Actions authenticates via Workload Identity Federation restricted to `ptripsp/prigovhealth`. |
| **Separation of duties** | Terraform (resources and IAM) is applied by a platform admin. The deployer identity can only evaluate, deploy, and smoke-test; production deploys require GitHub `production` environment approval. |
| **Least privilege** | Resource-scoped bindings (`run.invoker` on `mcp-datasus`, `secretAccessor` on `datasus-mcp-url`, `objectCreator` on the reports bucket, `READER` on `datasus_curated` BigQuery dataset). |
| **Secrets** | MCP endpoint stored in Secret Manager (`datasus-mcp-url`). Local developer overrides (`DATASUS_MCP_URL`, `MCP_ID_TOKEN`) are ignored automatically on managed runtimes. |
| **Service-to-service auth** | Private Cloud Run MCP behind Google-signed OIDC ID tokens with the service URL as audience, cached and refreshed automatically. |
| **Prompt & clinical safety** | Model Armor (prompt injection/jailbreak, malicious URLs, RAI, SDP) on prompts and responses + local deterministic rules blocking prompt injection and individual medical diagnosis/prescription requests (redirecting to UBS / Disque Saude 136). `GUARDRAILS_FAIL_MODE=closed` in production. |
| **Tool safety & FinOps** | Client-side Pydantic validation (`extra="forbid"`) on every MCP call; parameterized BigQuery queries with hard `maximum_bytes_billed` cap (zero LLM-generated SQL); human confirmation (`require_confirmation=True`) before GCS writes; sanitized object names. |
| **Data protection (LGPD)** | Cloud DLP (+ regex fallback) redacts CPF, **CNS (Cartao Nacional de Saude, 15 digits)**, CNPJ, email, phone, card, and names in logs and before Memory Bank; statistical small-cell suppression (`0 < n < 5` -> `"<5"`) in the MCP server prevents indirect re-identification; buckets enforce uniform access, public-access prevention, and versioning. |
| **Telemetry privacy** | Telemetry carries IDs, sizes, counts, latencies, `data_origin`, and suppression counters only. Message content is never copied into OTel spans (`GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY=true`, `ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS=false`, `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=NO_CONTENT`). |
| **Supply chain** | Bounded dependency ranges, Dependabot, `pip-audit` (agent and MCP server), and `gitleaks` in CI. |
