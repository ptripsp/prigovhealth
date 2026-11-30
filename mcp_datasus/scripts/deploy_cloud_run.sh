#!/usr/bin/env bash
set -euo pipefail

PROJECT_ID="${PROJECT_ID:?Set PROJECT_ID}"
REGION="${REGION:-us-central1}"
GCLOUD="${GCLOUD:-gcloud}"
SERVICE_NAME="${MCP_SERVICE_NAME:-mcp-datasus}"
SA_NAME="${MCP_SA_NAME:-mcp-datasus-sa}"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
BQ_DATASET="${DATASUS_BQ_DATASET:-datasus_curated}"

echo "Deploying private Cloud Run service ${SERVICE_NAME} in ${PROJECT_ID}/${REGION}..."

${GCLOUD} run deploy "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --source="mcp_datasus" \
  --service-account="${SA_EMAIL}" \
  --no-allow-unauthenticated \
  --ingress=all \
  --min-instances=0 \
  --max-instances=5 \
  --memory=1Gi \
  --cpu=1 \
  --timeout=60 \
  --set-env-vars="GOOGLE_CLOUD_PROJECT=${PROJECT_ID},DATASUS_BQ_DATASET=${BQ_DATASET},ENVIRONMENT=production,ENABLE_CLOUD_TRACE=true,BQ_MAX_BYTES_BILLED=262144000,SMALL_CELL_THRESHOLD=5"

echo "Done: ${SERVICE_NAME} deployed privately (OIDC required)."
