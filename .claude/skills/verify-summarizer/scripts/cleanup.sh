#!/usr/bin/env bash
# Remove one run's scratch dir. Never touches runs/verify-summarizer/ (the evidence).
# Usage: cleanup.sh <scratch-dir printed by run.sh>
set -euo pipefail

REPO_ROOT="$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)"
SCRATCH="${1:?usage: cleanup.sh <scratch-dir>}"

[[ -d "$SCRATCH" ]] || { echo "nothing to remove: $SCRATCH is not a directory"; exit 0; }
# Only delete a dir that run.sh made: right name, directly under the temp root, with run.sh's marker.
TMP_ROOT="$(cd "${TMPDIR:-/tmp}" && pwd -P)"
SCRATCH="$(cd "$SCRATCH" && pwd -P)"
case "$(basename "$SCRATCH")" in
  verify-summarizer.*) ;;
  *) echo "refusing: $SCRATCH was not made by run.sh (name)"; exit 2 ;;
esac
[[ "$(dirname "$SCRATCH")" == "$TMP_ROOT" ]] || { echo "refusing: $SCRATCH is not directly under $TMP_ROOT"; exit 2; }
[[ -f "$SCRATCH/.verify-summarizer-scratch" ]] || { echo "refusing: $SCRATCH has no run.sh marker"; exit 2; }

[[ -d "$SCRATCH" ]] && rm -rf -- "$SCRATCH" && echo "removed $SCRATCH"
[[ ! -e "$SCRATCH" ]] || { echo "scratch still present: $SCRATCH"; exit 1; }

echo "evidence kept:"
ls -1d "$REPO_ROOT"/runs/verify-summarizer/*/ 2>/dev/null || { echo "no evidence found"; exit 1; }
