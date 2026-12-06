#!/usr/bin/env bash
# Drive one Summarizer run the way the Mail rule does, without sending email.
# Usage: run.sh <alert.eml> [max-articles=3]
# Prints SCRATCH=<dir> and EVIDENCE=<dir>. Exit code is the CLI's exit code.
set -uo pipefail

REPO_ROOT="$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)"
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

ALERT="${1:?usage: run.sh <alert.eml> [max-articles]}"
MAX="${2:-3}"
[[ -f "$ALERT" ]] || { echo "no such file: $ALERT"; exit 2; }

TS="$(date +%Y%m%d-%H%M%S)"
EVIDENCE="$REPO_ROOT/runs/verify-summarizer/$TS"
mkdir -p "$EVIDENCE"

"$SKILL_DIR/scripts/doctor.sh" > "$EVIDENCE/doctor.txt" 2>&1
doctor_rc=$?
cat "$EVIDENCE/doctor.txt"
if [[ $doctor_rc -ne 0 ]]; then
  echo "doctor failed; not driving. Evidence: $EVIDENCE"
  exit 3
fi

SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/verify-summarizer.XXXXXX")"
# With alert.eml present, cli.py skips capture_alert (the Mail.app AppleScript), as on the Mail rule path.
cp "$ALERT" "$SCRATCH/alert.eml"
[[ -s "$SCRATCH/alert.eml" ]] || { echo "alert.eml not staged"; exit 2; }

STATUS_LOG="$REPO_ROOT/runs/summarizer-status.log"
before=$( [[ -f "$STATUS_LOG" ]] && wc -l < "$STATUS_LOG" || echo 0 )

# Never add --smtp-send here. Without it the CLI writes digest.eml as a file and sends nothing.
cmd=(.venv/bin/python3 -m Summarizer.cli run --output-dir "$SCRATCH" --max-articles "$MAX")
echo "+ ${cmd[*]}" | tee "$EVIDENCE/transcript.txt"
"${cmd[@]}" >> "$EVIDENCE/transcript.txt" 2>&1
rc=$?

mkdir -p "$EVIDENCE/run" && cp -R "$SCRATCH"/. "$EVIDENCE/run/"
[[ -f "$STATUS_LOG" ]] && tail -n +"$((before + 1))" "$STATUS_LOG" > "$EVIDENCE/status-log-lines.txt"

{
  echo "alert: $ALERT"
  echo "max_articles: $MAX"
  echo "exit_code: $rc"
  echo "scratch: $SCRATCH"
  echo "commit: $(git rev-parse --short HEAD)"
  if grep -q '\[smtp\]' "$SCRATCH/workflow.log" 2>/dev/null; then
    echo "NO_SEND_CHECK: FAIL ([smtp] line in workflow.log)"
  elif grep -q 'SMTP: Yes' "$EVIDENCE/status-log-lines.txt" 2>/dev/null; then
    echo "NO_SEND_CHECK: FAIL (status log says SMTP: Yes)"
  else
    echo "NO_SEND_CHECK: PASS (no [smtp] line, status log SMTP: No)"
  fi
  echo "files:"
  (cd "$EVIDENCE/run" && find . -type f | sort | sed 's/^/  /')
} > "$EVIDENCE/RESULT.txt"

cat "$EVIDENCE/RESULT.txt"
echo "SCRATCH=$SCRATCH"
echo "EVIDENCE=$EVIDENCE"
exit $rc
