#!/usr/bin/env bash
# Stages the Lambda artefacts that infra/lambda.tf's archive_file data sources
# zip at plan time. Run from anywhere; must run BEFORE terraform plan/apply
# (locally and in CI), because archive_file zips whatever is on disk.
#
# Two artefacts:
#
#   infra/build/worker_src/   the worker package: handler + se_coach + the
#                             bundled policy rubric. The rubric ships WITH the
#                             code because it is trusted engine policy, not
#                             retrievable corpus (content/schema.md section 5).
#
#   infra/build/layer/python/ the deps layer: pydantic and its dependencies,
#                             pinned in infra/layer-requirements.txt. Built with
#                             explicit manylinux/cp313 targeting so the same
#                             command produces Lambda-compatible wheels from
#                             macOS and from CI. pyyaml is NOT here: the RBAC
#                             matrix is code and assignments arrive as JSON
#                             from SSM, so yaml is a dev/test dependency only.
#
# The receiver needs no staging: it is stdlib + runtime boto3 and zips
# straight from src/receiver/.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD="${ROOT}/infra/build"

# --- Worker package ---
STAGE="${BUILD}/worker_src"
rm -rf "${STAGE}"
mkdir -p "${STAGE}/policy"

cp "${ROOT}/src/worker/worker.py" "${STAGE}/"
cp -R "${ROOT}/src/se_coach" "${STAGE}/se_coach"
cp "${ROOT}/content/policy/meddpicc-rubric.md" "${STAGE}/policy/"

# No __pycache__ in either artefact; determinism matters for source_code_hash.
find "${STAGE}" -type d -name "__pycache__" -exec rm -rf {} +

# --- Deps layer ---
LAYER="${BUILD}/layer/python"
rm -rf "${BUILD}/layer"
mkdir -p "${LAYER}"

python3 -m pip install --requirement "${ROOT}/infra/layer-requirements.txt" \
  --require-hashes \
  --platform manylinux2014_x86_64 \
  --implementation cp \
  --python-version 3.13 \
  --only-binary=:all: \
  --no-compile \
  --target "${LAYER}" \
  --quiet

find "${BUILD}/layer" -type d -name "__pycache__" -exec rm -rf {} +

echo "staged: ${STAGE}"
echo "layer:  ${LAYER} ($(du -sh "${LAYER}" | cut -f1))"
