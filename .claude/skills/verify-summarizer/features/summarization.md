# Article summarization

Each fetched article is classified (RESEARCH, NEWS, PRESS_RELEASE, OPINION) and summarized by LM Studio into 4 labeled bullets, one article at a time.

## Sub-features

- Preflight: picks a model (`--model`, else a loaded `LMSTUDIO_PREFERRED_MODELS` entry, else any loaded LLM) and checks it is loaded (`[preflight]` lines in `workflow.log`).
- Per-article summary to `articles/NN-<slug>.summary.json` and to `summaries.json`.
- Bullet labels by type, from `config.SUMMARY_PROMPTS` (RESEARCH: KEY FINDING / METHODOLOGY / IMPLICATION / CONCERN; NEWS: KEY DEVELOPMENT / TACTICAL WIN / MARKET SIGNAL / CONCERN).

## How to get to it (user POV)

Automatic step of every run. The user sees it as the bullets under each article in the digest.

## Driving it with run.sh

Needs `LLM_READY=yes`.

```bash
.claude/skills/verify-summarizer/scripts/run.sh Summarizer/Samples/google-alert-sample-2025-10-06.eml 2
E=<EVIDENCE>
PY="$(sed -n 's/^PY=\(.*\) (from .*/\1/p' "$E/doctor.txt")"
grep '\[preflight\]' "$E/run/workflow.log"
"$PY" -c 'import json,sys; [print(s["title"], s.get("model"), len(s["summary"])) for s in json.load(open(sys.argv[1]))]' "$E/run/summaries.json"
```

Proof: a `[preflight]` line naming a model the doctor listed as loaded, one entry in `summaries.json` per successfully summarized article (fetched articles whose summary failed appear as `[missing]` lines instead), 4 bullets each with the labels for its type, and bullet text that matches the article's `content.md`.

## Gotchas

- If LM Studio is up with no LLM loaded, the preflight runs `lms load` on a downloaded preferred model. The doctor refuses that state. Loading a model is the user's call.
- If LM Studio is down, the preflight message depends on config. With `LMSTUDIO_MODEL` set (or `--model`), it is `Cannot proceed: Model '<name>' not found - check .env ...`, even when that model is downloaded. Without either, it is `Cannot proceed: No LM Studio model available: nothing loaded, ...`. In both cases the real cause is the unreachable server.
- `OLLAMA_ENABLED=true` sends failures to Ollama, whose recovery path kills `ollama serve` by name. The doctor refuses that state.
