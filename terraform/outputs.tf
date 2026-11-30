output "agent_service_account" {
  value = google_service_account.agent_runtime.email
}

output "mcp_service_account" {
  value = google_service_account.mcp_server.email
}

output "deployer_service_account" {
  value = google_service_account.deployer.email
}

output "reports_bucket" {
  value = google_storage_bucket.reports.name
}

output "mcp_audience" {
  value = data.google_cloud_run_v2_service.mcp.uri
}

output "github_wif_provider" {
  value = var.enable_github_wif ? google_iam_workload_identity_pool_provider.github[0].name : ""
}
