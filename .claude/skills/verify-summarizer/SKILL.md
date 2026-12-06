---
name: verify-summarizer
description: Drive the AppletScriptorium Summarizer CLI the way the Mail rule does (alert .eml in, links, fetched articles, LM Studio summaries, digest files out) and capture evidence, without sending email or touching Mail.app. Use to prove a Summarizer change works end to end, to check whether the local LM Studio setup can run the pipeline, or before opening a PR that touches Summarizer/.
---

# verify-summarizer

Summarizer is a Python CLI (`<python> -m Summarizer.cli run`). In production a Mail rule (`Summarizer/templates/process-alert.scpt`) saves the alert as `<output-dir>/alert.eml` and runs the CLI with `--email-digest <recipient> --smtp-send`. This skill runs the same CLI on the same path, minus `--smtp-send` and minus `--email-digest`, so any `digest.eml` recipients come from `ALERT_DIGEST_EMAIL` or topic routing, not the rule's recipient. Feature map: [features/README.md](features/README.md).

## Hard rules

- Never pass `--smtp-send`. `.env` holds real SMTP credentials and `ALERT_DIGEST_EMAIL`. Without `--smtp-send` the CLI writes `digest.eml` as a file and sends nothing (`cli.py` calls `send_digest_via_smtp`, the one `smtplib` send site in `Summarizer/`, only under `args.smtp_send`).
- Never run `Summarizer/bin/run_alert.sh`. It can run `mail -s` and post macOS notifications.
- Always stage `<output-dir>/alert.eml` before the run. Without it, `cli.capture_alert` runs `fetch-alert-source.applescript` against Mail.app.
- Never call `lms` to check LM Studio. `lms ps` starts the LM Studio service. Use HTTP (`doctor.sh` does).
- Never drive with `OLLAMA_ENABLED=true`. The Ollama fallback runs `pkill -f "ollama serve"`, which kills the user's Ollama.
- Shell env vars cannot override `.env`: `cli.py` calls `load_dotenv(..., override=True)`. Read effective config through `doctor.sh`, not `env`.

## Launch

There is no server. A run is one CLI process that exits.

The scripts use the same Python as the Mail rule (`scripts/python.sh`), in this order:

1. `$SUMMARIZER_PYTHON`, if set: a path, or a command name found on `PATH`.
2. `pythonPath` from the installed Mail rule script, `~/Library/Application Scripts/com.apple.mail/process-alert.scpt`. On Jester (2026-12-06) this is `/opt/homebrew/bin/python3.14`, and there is no `.venv`.
3. The repo's `.venv/bin/python3`. To create it: `python3 -m venv .venv && .venv/bin/pip install -r Summarizer/requirements.txt`.

The doctor prints the one it picked as `PY=... (from ...)`. Use that interpreter for any manual command below that says `<python>`.

The LLM step needs LM Studio already running with an LLM loaded at `LMSTUDIO_BASE_URL`. `config.py` has no default; the value comes from the local `.env`. Starting LM Studio and loading a model is the user's call. If LM Studio is down, a run still drives alert intake and link extraction, then stops at the preflight with exit 1.

## Doctor

Run first, and whenever a run looks wrong. Read-only.

```bash
.claude/skills/verify-summarizer/scripts/doctor.sh
```

It prints the commit, effective `LMSTUDIO_BASE_URL`, `OLLAMA_ENABLED`, whether recipients and SMTP are configured, the loaded LM Studio LLMs, `LLM_READY=yes|no`, and whether `url-to-md` is installed. Exit 1 means do not drive:

- no Python found (see Launch) or `Summarizer.cli` does not import;
- `OLLAMA_ENABLED=True`;
- LM Studio is up with no LLM loaded (the preflight would run `lms load`; ask the user first);
- `runs/verify-summarizer/` is not git-ignored.

`LLM_READY=no` with exit 0 means only intake and link extraction can be proven when `LMSTUDIO_BASE_URL` is set but LM Studio is unreachable (the run stops at the preflight). With `LMSTUDIO_BASE_URL` unset, the CLI skips the preflight, still fetches and cleans articles, and then fails each summary, so article fetch and clean can be proven too.

## Drive

```bash
.claude/skills/verify-summarizer/scripts/run.sh <alert.eml> [max-articles, default 3]
```

Example with the committed fixture:

```bash
.claude/skills/verify-summarizer/scripts/run.sh Summarizer/Samples/google-alert-sample-2025-10-06.eml 3
```

`run.sh` runs the doctor (stops if it fails), makes a scratch output dir with `mktemp -d $TMPDIR/verify-summarizer.XXXXXX`, copies the alert to `alert.eml`, runs `<python> -m Summarizer.cli run --output-dir <scratch> --max-articles N`, copies everything to the evidence dir, and checks that nothing was sent. It prints `SCRATCH=` and `EVIDENCE=` and exits with the CLI's exit code.

Alert inputs: `Summarizer/Samples/google-alert-sample-2025-10-06.eml` (has a committed expected link list), `Summarizer/Samples/google-alert-sample-2025-10-07.eml`, `Summarizer/pro-20251027.eml`. Keep `--max-articles` small: the articles are from 2025 and some sites block bots.

Each feature file says which output proves it and how to check.

## Evidence

Location: `runs/verify-summarizer/<YYYYMMDD-HHMMSS>.<random>/` in the repo (git-ignored through `runs/`). Contents:

- `doctor.txt`: doctor output for this run.
- `transcript.txt`: the exact command and full CLI output.
- `run/`: copy of the output dir (`alert.eml`, `alert.tsv`, `workflow.log`, `articles/`, `digest.html`, `digest.txt`, `summaries.json`, `digest.eml` when produced).
- `status-log-lines.txt`: the lines this run appended to `runs/summarizer-status.log`.
- `RESULT.txt`: exit code, scratch path, commit, `NO_SEND_CHECK`, and the file list.

Proof standards:

- Drive the CLI with a real alert file. Do not call module functions or test helpers as proof.
- Capture the action (transcript) and the resulting state (files, status-log line), not only the digest.
- Check side effects: `NO_SEND_CHECK: PASS` needs no `[smtp]` line in `workflow.log`, at least one new status-log row, and `SMTP: No` in it. A missing row is a FAIL, not a pass. The status-log line itself is a side effect (see Isolation).
- No mocks. The only external boundaries are article sites and LM Studio, and the run uses the real ones.
- A run where LM Studio is down proves intake and link extraction only. Report the other features as unverified. Never fake summaries to get a digest.

## Isolation

- Each run gets its own scratch and evidence dirs. `run.sh` still allows one verify run at a time (lock dir `runs/verify-summarizer/.lock`), so the status-log window holds only that run's rows. A Mail-rule run at the same moment can still add a row; a row with `SMTP: Yes` then fails the no-send check, which errs on the safe side.
- All runs append one line to the shared `runs/summarizer-status.log`, which the production Mail rule also writes. This cannot be redirected without a code change (`cli.STATUS_LOG`). Do not edit or truncate that log; `run.sh` copies this run's lines into the evidence.
- LM Studio is shared with the user. Do not load, unload, or switch models.

## Cleanup

```bash
.claude/skills/verify-summarizer/scripts/cleanup.sh <SCRATCH printed by run.sh>
```

It removes only a dir named `verify-summarizer.*` directly under `$TMPDIR` (or `/tmp`) that holds the marker `run.sh` writes, confirms it is gone, and lists the evidence dirs that remain. A run starts no background processes; the CLI exits on its own. Do not delete `runs/verify-summarizer/`. Run cleanup after failed runs too.

## Surfaces not driven by this skill

- Manual capture from Mail.app: `run` without a staged `alert.eml`, optionally with `--subject-filter`. It reads the user's inbox through AppleScript and needs Automation permission.
- The Mail rule itself (`process-alert.scpt`, `setup-mail-rule.sh`): it sends email by design.
- `cli eval`: model benchmarking, not a user path.
