resource "google_bigquery_dataset" "datasus_curated" {
  dataset_id                  = var.bq_dataset_id
  project                     = var.project_id
  location                    = "US"
  description                 = "Pre-aggregated monthly DATASUS public health tables (CNES, SIH, SIA, SIM, Vigilancia)."
  delete_contents_on_destroy  = false

  access {
    role          = "OWNER"
    special_group = "projectOwners"
  }

  access {
    role          = "READER"
    user_by_email = google_service_account.mcp_server.email
  }
}

resource "google_secret_manager_secret" "mcp_url" {
  secret_id = "datasus-mcp-url"
  project   = var.project_id

  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "mcp_url_latest" {
  secret      = google_secret_manager_secret.mcp_url.id
  secret_data = "${data.google_cloud_run_v2_service.mcp.uri}/mcp"
}

resource "google_storage_bucket" "reports" {
  name                        = "${var.project_id}-datasus-advisor-reports"
  project                     = var.project_id
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  versioning {
    enabled = true
  }

  lifecycle_rule {
    condition {
      age = 365
    }
    action {
      type = "Delete"
    }
  }
}

resource "google_storage_bucket" "staging" {
  name                        = "${var.project_id}-datasus-advisor-staging"
  project                     = var.project_id
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  versioning {
    enabled = true
  }
}

resource "google_storage_bucket_object" "methodology_kb" {
  name   = "kb/sus_methodology.txt"
  bucket = google_storage_bucket.staging.name
  source = "${path.module}/../docs/knowledge/sus_methodology.txt"
}
