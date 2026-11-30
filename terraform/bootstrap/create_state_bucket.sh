#!/usr/bin/env bash
set -euo pipefail

PROJECT_ID="${PROJECT_ID:?Set PROJECT_ID}"
REGION="${REGION:-us-central1}"
GCLOUD="${GCLOUD:-gcloud}"
BUCKET="gs://${PROJECT_ID}-tfstate"

${GCLOUD} storage buckets create "${BUCKET}" \
  --project="${PROJECT_ID}" \
  --location="${REGION}" \
  --uniform-bucket-level-access \
  --public-access-prevention || true

${GCLOUD} storage buckets update "${BUCKET}" --versioning
echo "Remote state bucket ready: ${BUCKET}"
