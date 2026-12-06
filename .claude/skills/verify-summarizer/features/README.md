# Summarizer feature map

User path: an alert email is captured, links are extracted, articles are fetched and summarized, and a digest is produced. Drive every feature with `scripts/run.sh` (see `../SKILL.md`).

| Feature | File | Needs LM Studio | Last proven |
|---|---|---|---|
| Alert intake and link extraction | [alert-intake-and-links.md](alert-intake-and-links.md) | No | 2026-12-06, commit e656db6 |
| Article fetching and cleaning | [article-fetch-and-clean.md](article-fetch-and-clean.md) | Yes, unless `LMSTUDIO_BASE_URL` is unset (then the preflight is skipped) | 2026-12-06 on Jester with the pre-resolver skill (no `.venv` there; re-prove with `scripts/python.sh`). 2 of 3 articles hit Cloudflare checks |
| Article summarization | [summarization.md](summarization.md) | Yes | 2026-12-06 on Jester with the pre-resolver skill (no `.venv` there; re-prove with `scripts/python.sh`). 2 of 3 articles hit Cloudflare checks |
| Digest output | [digest-output.md](digest-output.md) | Yes | 2026-12-06 on Jester with the pre-resolver skill (no `.venv` there; re-prove with `scripts/python.sh`). 2 of 3 articles hit Cloudflare checks |
| Run status and failure reporting | [run-status-and-failures.md](run-status-and-failures.md) | No for the failure path | Failure path only, 2026-12-06 |
