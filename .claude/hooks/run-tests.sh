#!/usr/bin/env bash
# PostToolUse hook: after Claude edits a Python file in qaztwin/ or tests/, run the test suite.
# Exit 2 feeds the failure back to Claude so it fixes it before moving on.
f=$(jq -r '.tool_input.file_path // .tool_response.filePath // empty')
case "$f" in
  */qaztwin/*.py|*/tests/*.py) ;;
  *) exit 0 ;;
esac
cd "$CLAUDE_PROJECT_DIR" || exit 0
[ -d tests ] && ls tests/test_*.py >/dev/null 2>&1 || exit 0
out=$(uv run pytest -q -x 2>&1)
if [ $? -ne 0 ]; then
  echo "Tests failed after editing $f:" >&2
  echo "$out" | tail -40 >&2
  exit 2
fi
exit 0
