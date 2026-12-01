#!/usr/bin/env bash
# Claude Code PostToolUse hook for Edit and Write (see .claude/settings.json).
# Formats the edited Python file with isort and black, then runs flake8 on it.
# Exit code 2 sends the problems that are left to Claude.

file=$(jq -r '.tool_response.filePath // .tool_input.file_path // empty')
[[ $file == *.py && -f $file ]] || exit 0

root=$(cd "${CLAUDE_PROJECT_DIR:-$(dirname "$0")/../..}" && pwd -P) || exit 0
file=$(cd "$(dirname "$file")" && pwd -P)/$(basename "$file")
[[ $file == "$root"/* ]] || exit 0 # not in this repository
path=${file#"$root"/}
case $path in
  content/code/*) exit 0 ;; # published word for word
  .venv/* | output/*) exit 0 ;;
esac

cd "$root" || exit 0
if ! uv --version >/dev/null 2>&1; then
  echo '{"systemMessage": "Python file not formatted: uv is not installed (brew install uv)."}'
  exit 0
fi

unset VIRTUAL_ENV # use the project environment, whatever is active
problems=$(
  {
    uv run --frozen --quiet isort --quiet --filter-files "$path"
    uv run --frozen --quiet black --quiet "$path"
    uv run --frozen --quiet flake8 "$path"
  } 2>&1
)
if [[ -n $problems ]]; then
  printf '%s\n' "$path was formatted, but this is left to fix:" "$problems" >&2
  exit 2
fi
