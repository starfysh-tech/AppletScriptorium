# Alert intake and link extraction

The CLI takes a saved Google Alert email (`alert.eml`), reads its From and Subject, and extracts each article's title, URL, publisher and snippet into `alert.tsv`.

## Sub-features

- Mail rule path: an existing `<output-dir>/alert.eml` is used as is (`workflow.log`: `Using existing alert.eml from Mail rule`).
- Header extraction for the status log (From, Subject).
- Link extraction to `<output-dir>/alert.tsv` (title, URL, publisher, snippet; tab-separated).
- Standalone extractor: `.venv/bin/python3 Summarizer/clean-alert.py <alert.eml>` prints the same rows to stdout, with LF endings (matches the fixture byte for byte on 2026-12-06).

## How to get to it (user POV)

The Mail rule saves an incoming alert and runs the CLI on it. Manually, a user runs `.venv/bin/python3 -m Summarizer.cli run --output-dir <dir>` with `alert.eml` already in `<dir>`.

## Driving it with run.sh

```bash
.claude/skills/verify-summarizer/scripts/run.sh Summarizer/Samples/google-alert-sample-2025-10-06.eml 3
E=<EVIDENCE printed by run.sh>
diff --strip-trailing-cr "$E/run/alert.tsv" Summarizer/Samples/google-alert-sample-2025-10-06-links.tsv && echo LINKS_MATCH
grep 'Using existing alert.eml' "$E/run/workflow.log"
cat "$E/status-log-lines.txt"
```

Proof: `LINKS_MATCH`, the `Using existing alert.eml` line, and a status-log line with `From: Google Alerts <googlealerts-noreply@google.com>` and `Links: 10`. This holds whether or not LM Studio is up.

## Gotchas

- The CLI writes `alert.tsv` with CRLF line endings (`csv.writer` default in `cli.write_link_tsv`). The committed fixture uses LF. Compare with `diff --strip-trailing-cr`.
- Committed expected link lists exist for `google-alert-sample-2025-10-06.eml` and `google-alert-sample-2025-10-07.eml` (`-links.tsv` and `-links.json` beside each). For other alerts, check the row count against the alert and spot-check URLs.
- If `alert.eml` is missing from the output dir, the CLI captures from Mail.app instead. `run.sh` always stages it.
