resource "google_service_account" "agent_runtime" {
  account_id   = "datasus-advisor-sa"
  display_name = "DATASUS Health Advisor Runtime SA"
  project      = var.project_id
}

resource "google_service_account" "mcp_server" {
  account_id   = "mcp-datasus-sa"
  display_name = "DATASUS MCP Server Cloud Run SA"
  project      = var.project_id
}

resource "google_service_account" "deployer" {
  account_id   = "datasus-advisor-deployer"
  display_name = "DATASUS Advisor CI/CD Deployer SA"
  project      = var.project_id
}

# Agent Runtime least-privilege project roles
resource "google_project_iam_member" "agent_roles" {
  for_each = toset([
    "roles/aiplatform.user",
    "roles/modelarmor.user",
    "roles/dlp.user",
    "roles/discoveryengine.viewer",
    "roles/cloudtrace.agent",
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
  ])
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.agent_runtime.email}"
}

# Resource-scoped: call private MCP Cloud Run service
resource "google_cloud_run_v2_service_iam_member" "agent_invokes_mcp" {
  project  = var.project_id
  location = var.region
  name     = data.google_cloud_run_v2_service.mcp.name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.agent_runtime.email}"
}

# Resource-scoped: read MCP endpoint secret only
resource "google_secret_manager_secret_iam_member" "agent_reads_mcp_url" {
  project   = var.project_id
  secret_id = google_secret_manager_secret.mcp_url.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.agent_runtime.email}"
}

# Resource-scoped: write-only approved reports to GCS
resource "google_storage_bucket_iam_member" "agent_writes_reports" {
  bucket = google_storage_bucket.reports.name
  role   = "roles/storage.objectCreator"
  member = "serviceAccount:${google_service_account.agent_runtime.email}"
}

# MCP server SA: BigQuery jobUser + telemetry (dataViewer scoped to curated dataset in data_plane.tf)
resource "google_project_iam_member" "mcp_roles" {
  for_each = toset([
    "roles/bigquery.jobUser",
    "roles/cloudtrace.agent",
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
  ])
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.mcp_server.email}"
}

# Deployer SA (separation of duties: evaluate/deploy/smoke-test only, no IAM admin)
resource "google_project_iam_member" "deployer_roles" {
  for_each = toset([
    "roles/aiplatform.user",
    "roles/storage.objectAdmin",
    "roles/logging.logWriter",
  ])
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.deployer.email}"
}
