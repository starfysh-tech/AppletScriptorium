# Digest output

After summarization the CLI renders the digest the user receives: HTML and plaintext with an executive summary, per-article bullets, cross-article insights, and a list of missing articles. With recipients configured, it also writes `digest.eml`, the message the Mail rule would send.

## Sub-features

- `digest.html` and `digest.txt` (same insights in both).
- `summaries.json`.
- Cross-article insights: one LLM call; needs at least `CROSS_ARTICLE_MIN_ARTICLES` articles (default 3) from `CROSS_ARTICLE_MIN_SOURCES` sources (default 2).
- Missing-articles section, with each failure and its reason.
- `digest.eml` with subject `Google Alert Intelligence: <topic> (<count> articles) — <date>`, when recipients come from `--email-digest`, `ALERT_DIGEST_EMAIL` or `Summarizer/topic-routing.json`.

## How to get to it (user POV)

In production the user gets the digest as an email. In this skill the user-visible result is `digest.html` in the evidence dir. Open it in a browser to see what the email would show.

## Driving it with run.sh

Needs `LLM_READY=yes`. Use 3 or more articles to exercise cross-article insights. `run.sh` passes no `--email-digest`, so `digest.eml` is written only when the doctor shows `ALERT_DIGEST_EMAIL_SET=True` or a topic-routing file matches the alert's topic. Without a recipient, skip the `digest.eml` checks and report that sub-feature as not covered.

```bash
.claude/skills/verify-summarizer/scripts/run.sh Summarizer/Samples/google-alert-sample-2025-10-06.eml 4
E=<EVIDENCE>
ls -l "$E/run/digest.html" "$E/run/digest.txt" "$E/run/summaries.json"
# When the doctor showed a recipient, digest.eml must exist:
if [[ -f "$E/run/digest.eml" ]]; then
  grep -m1 '^Subject:' "$E/run/digest.eml"
else
  echo "digest.eml missing (FAIL if a recipient was configured)"
fi
grep NO_SEND_CHECK "$E/RESULT.txt"
```

Proof: the three digest files exist (and `digest.eml` when a recipient is configured); every title in `summaries.json` appears in `digest.html` and `digest.txt`; every `[missing]` line in the transcript appears in the missing section; when present, `digest.eml` has the subject above with the alert's topic; and `NO_SEND_CHECK: PASS`.

## Gotchas

- The addresses in `digest.eml` are real (from the repo's env file or topic routing). The file is safe; sending it is not. Never pass `--smtp-send`, and never feed `digest.eml` to `send_digest_via_smtp`.
- No-send was first observed on a run that reached the digest step on 2026-12-06 on Jester: exit 0 and `NO_SEND_CHECK: PASS`. It also rests on code reading: the one `smtplib` send site (`cli.send_digest_via_smtp`) is called only under `--smtp-send`. That run's recipient setup is not recorded, so re-confirm with `digest.eml` present.
- With 0 summaries and 0 failures, no digest is rendered (`No summaries generated; skipping digest rendering`).
- Insights are optional in the code: if the LLM call fails, the section is left out and the run still succeeds. Check that the section is present when proving insights.
