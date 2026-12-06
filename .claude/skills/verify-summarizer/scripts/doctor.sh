#!/usr/bin/env bash
# Read-only: is this checkout worth driving, and how far can a run get?
# Exit 0 = safe to drive. Exit 1 = do not drive (reason printed).
# Probes LM Studio over HTTP only: `lms` starts the LM Studio service as a side effect.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"
cd "$REPO_ROOT"
# shellcheck source=python.sh
source "$SCRIPT_DIR/python.sh" "$REPO_ROOT"
fail=0

echo "repo:   $REPO_ROOT"
echo "commit: $(git rev-parse --short HEAD) ($(git branch --show-current))"

if [[ -z "$PY" || ! -x "$PY" ]]; then
  echo "FAIL python: no interpreter found${PY:+ ($PY is not executable)}. Set SUMMARIZER_PYTHON, install the Mail rule (./setup-mail-rule.sh), or create .venv."
  exit 1
fi
echo "PY=$PY (from $PY_SOURCE)"

# Effective config after cli.py loads .env with override=True (shell env vars cannot win over .env).
cfg="$("$PY" - <<'EOF'
import os
from Summarizer import cli  # noqa: F401  (loads .env exactly as a real run does)
from Summarizer import config as c
print(f"LMSTUDIO_BASE_URL={c.LMSTUDIO_BASE_URL or ''}")
print(f"OLLAMA_ENABLED={c.OLLAMA_ENABLED}")
print(f"ALERT_DIGEST_EMAIL_SET={bool(os.environ.get('ALERT_DIGEST_EMAIL'))}")
print(f"SMTP_CONFIGURED={bool(os.environ.get('SMTP_USERNAME') and os.environ.get('SMTP_PASSWORD'))}")
EOF
)" || { echo "FAIL import: Summarizer.cli does not import"; exit 1; }
echo "$cfg"
base_url="$(sed -n 's/^LMSTUDIO_BASE_URL=//p' <<<"$cfg")"

if grep -q '^OLLAMA_ENABLED=True' <<<"$cfg"; then
  echo "FAIL ollama: OLLAMA_ENABLED is true. The Ollama path runs 'pkill -f \"ollama serve\"' and can kill the user's Ollama. Do not drive."
  fail=1
fi

[[ -f Summarizer/topic-routing.json ]] && echo "note: Summarizer/topic-routing.json exists; topic routing can replace recipients in digest.eml (file only, nothing is sent without --smtp-send)"

llm_ready=no
if [[ -z "$base_url" ]]; then
  echo "lmstudio: LMSTUDIO_BASE_URL unset; summarization will fail per article"
else
  models_json="$(curl -sf -m 5 "$base_url/api/v0/models" || true)"
  if [[ -z "$models_json" ]]; then
    echo "lmstudio: server not reachable at $base_url (run stops at preflight, after link extraction; no 'lms' call is made)"
  else
    loaded="$("$PY" -c 'import json,sys; d=json.load(sys.stdin); print(" ".join(m["id"] for m in d.get("data",[]) if m.get("state")=="loaded" and m.get("type") in ("llm","vlm")))' <<<"$models_json")"
    if [[ -n "$loaded" ]]; then
      echo "lmstudio: loaded LLMs: $loaded"
      llm_ready=yes
    else
      echo "FAIL lmstudio: server up but no LLM loaded. Preflight would run 'lms load' on a downloaded model. Load one yourself or ask the user first."
      fail=1
    fi
  fi
fi
echo "LLM_READY=$llm_ready"

command -v url-to-md >/dev/null && echo "url-to-md: $(command -v url-to-md)" || echo "url-to-md: not installed (403/429/503 sites fall through to Jina or fail)"

if git check-ignore -q runs/verify-summarizer/probe; then
  echo "evidence dir: runs/verify-summarizer/ (git-ignored)"
else
  echo "FAIL evidence: runs/verify-summarizer/ is not git-ignored"
  fail=1
fi

exit $fail
