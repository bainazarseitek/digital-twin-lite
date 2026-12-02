#!/usr/bin/env bash
# One command before a commit or a demo: lint, tests, and (if a browser is available) the jury walk-through.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "== lint";  uvx ruff check qaztwin tests
echo "== tests"; uv run pytest -q
if [[ -n "${PW:-}" ]]; then
  port=8040; data=$(mktemp -d)
  PORT=$port QAZTWIN_NO_BROWSER=1 QAZTWIN_DATA="$data" uv run qaztwin >/dev/null 2>&1 &
  pid=$!; trap 'kill $pid 2>/dev/null; rm -rf "$data"' EXIT
  for _ in $(seq 1 30); do curl -sf "http://localhost:$port/api/health" >/dev/null && break; sleep 0.5; done
  echo "== browser walk-through"; BASE="http://localhost:$port" SHOTS="${SHOTS:-$data/shots}" node scripts/ui_smoke.cjs
  echo "== end to end as a new user"; BASE="http://localhost:$port" SHOTS="${SHOTS:-$data/shots}" node scripts/e2e_user.cjs
else
  echo "== browser walk-through skipped (set PW to a folder containing node_modules/playwright)"
fi
