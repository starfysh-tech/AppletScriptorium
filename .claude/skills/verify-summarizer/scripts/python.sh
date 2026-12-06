#!/usr/bin/env bash
# Sourced by doctor.sh and run.sh. Sets PY to the interpreter the Mail rule uses, and PY_SOURCE to where it came from.
# Order: $SUMMARIZER_PYTHON, then the installed Mail rule script's pythonPath, then the repo's .venv.
# Usage: source scripts/python.sh "$REPO_ROOT"

_repo_root="${1:?repo root}"
_mail_script="$HOME/Library/Application Scripts/com.apple.mail/process-alert.scpt"
PY=""
PY_SOURCE=""

if [[ -n "${SUMMARIZER_PYTHON:-}" ]]; then
  # Accept a path or a command name on PATH.
  PY="$(command -v "$SUMMARIZER_PYTHON" 2>/dev/null || echo "$SUMMARIZER_PYTHON")"; PY_SOURCE="SUMMARIZER_PYTHON"
elif [[ -f "$_mail_script" ]] && _rule_py="$(sed -n 's/.*set pythonPath to "\([^"]*\)".*/\1/p' "$_mail_script" 2>/dev/null | head -n 1)" && [[ -n "$_rule_py" && "$_rule_py" != "{{PYTHON_PATH}}" ]]; then
  PY="$_rule_py"; PY_SOURCE="Mail rule ($_mail_script)"
elif [[ -x "$_repo_root/.venv/bin/python3" ]]; then
  PY="$_repo_root/.venv/bin/python3"; PY_SOURCE="repo .venv"
fi
unset _repo_root _mail_script _rule_py
