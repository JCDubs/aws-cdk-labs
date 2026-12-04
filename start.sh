#!/usr/bin/env bash
# Start the AWS CDK lessons: installs what's missing, then opens the home page.
#   ./start.sh                                   # uses AWS_PROFILE / .env
#   ./start.sh --profile my-sandbox --region eu-west-2
set -euo pipefail
cd "$(dirname "$0")"

need() { command -v "$1" >/dev/null 2>&1 || { echo "Missing $1. $2" >&2; exit 1; }; }
need node "Install Node.js 22 or later: https://nodejs.org/"
need npm  "It ships with Node.js."
need uv   "Install uv: https://docs.astral.sh/uv/getting-started/installation/"

# Node side: CDK CLI, Deno (runs the TypeScript projects), aws-cdk-lib for TypeScript, the code editor.
if [ ! -d node_modules ] || [ package-lock.json -nt node_modules/.package-lock.json ]; then
  echo "Installing Node packages..."
  npm ci --no-audit --no-fund
fi

# Python side: the lab server, aws-cdk-lib for Python, boto3 for the checks.
uv sync --frozen --quiet

exec uv run --frozen labs "$@"
