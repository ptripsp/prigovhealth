variable "project_id" {
  type        = string
  description = "Target Google Cloud project ID."
}

variable "region" {
  type        = string
  default     = "us-central1"
  description = "Primary GCP region for Agent Runtime and Cloud Run."
}

variable "mcp_service_name" {
  type        = string
  default     = "mcp-datasus"
  description = "Name of the private Cloud Run MCP service."
}

variable "bq_dataset_id" {
  type        = string
  default     = "datasus_curated"
  description = "Curated BigQuery dataset holding pre-aggregated monthly DATASUS tables."
}

variable "github_repository" {
  type        = string
  default     = "ptripsp/prigovhealth"
  description = "GitHub repository allowed to impersonate the deployer SA via WIF."
}

variable "enable_github_wif" {
  type        = bool
  default     = true
  description = "Whether to provision Workload Identity Federation for GitHub Actions."
}

variable "billing_account" {
  type        = string
  default     = ""
  description = "Optional billing account ID for monthly budget alerts (set in private.tfvars)."
}

variable "alert_email" {
  type        = string
  default     = ""
  description = "Optional alert notification email (set in private.tfvars)."
}

variable "monthly_budget_usd" {
  type        = number
  default     = 100
  description = "Monthly budget threshold in USD."
}
