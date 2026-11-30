resource "google_logging_metric" "tool_errors" {
  name    = "datasus_advisor/tool_errors"
  project = var.project_id
  filter  = "jsonPayload.event=\"tool_outcome\" AND jsonPayload.status=\"error\""
  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
  }
}

resource "google_logging_metric" "guardrail_blocked" {
  name    = "datasus_advisor/guardrail_blocked"
  project = var.project_id
  filter  = "jsonPayload.message=\"guardrail_blocked\""
  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
  }
}

resource "google_logging_metric" "memory_generation_failed" {
  name    = "datasus_advisor/memory_generation_failed"
  project = var.project_id
  filter  = "jsonPayload.event=\"memory_generation_failed\""
  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
  }
}

resource "google_logging_metric" "mcp_fallback_reads" {
  name    = "mcp_datasus/fallback_reads"
  project = var.project_id
  filter  = "jsonPayload.event=\"mcp_tool_outcome\" AND jsonPayload.data_origin=\"fallback_seed_ram\""
  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
  }
}

resource "google_logging_metric" "small_cell_suppressions" {
  name    = "mcp_datasus/small_cell_suppressions"
  project = var.project_id
  filter  = "jsonPayload.event=\"mcp_tool_outcome\" AND jsonPayload.small_cell_suppressions>0"
  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
  }
}
