# Run status and failure reporting

Every run appends one line to `runs/summarizer-status.log`, and the CLI exits non-zero when the run produced no summaries or hit an error. This is how the user finds out that a Mail-rule run failed.

## Sub-features

- Status-log line: timestamp, From, Subject (truncated to 40 chars), Links, Fetched, Summaries, Failed, Digest, SMTP, Status.
- `Status: FAILED - <reason>` for an exception (for example the LM Studio preflight) or for 0 summaries (`No article links found` or `No summaries generated`).
- Exit code 1 for any failed run (`PipelineFailed` or the re-raised exception).
- `[missing] <url> — <reason>` lines in `workflow.log` for each failed article.

## How to get to it (user POV)

The user reads `runs/summarizer-status.log`, or notices that no digest arrived.

## Driving it with run.sh

Failure path, LM Studio down (proven 2026-12-06):

```bash
.claude/skills/verify-summarizer/scripts/run.sh Summarizer/Samples/google-alert-sample-2025-10-06.eml 3
E=<EVIDENCE>
grep exit_code "$E/RESULT.txt"
cat "$E/status-log-lines.txt"
```

Proof: `exit_code: 1` and exactly one new status-log line with `Links: 10 | Fetched: 0 | Summaries: 0`, `Digest: No`, `SMTP: No`, and `Status: FAILED - Cannot proceed: ...`.

Success path (needs `LLM_READY=yes`): `exit_code: 0`, and a line whose `Summaries:` count equals the entries in `summaries.json`, with `Status: SUCCESS`.

## Gotchas

- The status log is shared with the production Mail rule. Every verification run adds a line there. Do not edit or truncate it.
- The log also holds lines with empty From and Subject dated 2026-10-11, which look like test-suite runs. Match on the timestamp in `status-log-lines.txt`, not on content.
