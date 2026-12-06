#!/usr/bin/env bash
# Remove one run's scratch dir. Never touches runs/verify-summarizer/ (the evidence).
# Usage: cleanup.sh <scratch-dir printed by run.sh>
set -euo pipefail

REPO_ROOT="$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)"
SCRATCH="${1:?usage: cleanup.sh <scratch-dir>}"

case "$(basename "$SCRATCH")" in
  verify-summarizer.*) ;;
  *) echo "refusing: $SCRATCH was not made by run.sh"; exit 2 ;;
esac

[[ -d "$SCRATCH" ]] && rm -rf -- "$SCRATCH" && echo "removed $SCRATCH"
[[ ! -e "$SCRATCH" ]] || { echo "scratch still present: $SCRATCH"; exit 1; }

echo "evidence kept:"
ls -1d "$REPO_ROOT"/runs/verify-summarizer/*/ 2>/dev/null || { echo "no evidence found"; exit 1; }
