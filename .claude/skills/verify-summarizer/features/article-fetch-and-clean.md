# Article fetching and cleaning

For each extracted link (capped by `--max-articles`), the CLI fetches the page in parallel (5 workers) and converts it to Markdown. Blocked sites (403/429/503) fall back to `url-to-md`, then Jina Reader.

## Sub-features

- httpx fetch to `articles/NN-<slug>.html`.
- Markdown fallback to `articles/NN-<slug>.fallback.md` (url-to-md, then Jina with `JINA_API_KEY`).
- Cleaning to `articles/NN-<slug>.content.md` (trafilatura, then readability + markdownify).
- Retry with the Markdown fallback when the extracted text is too short or looks like a block page.
- `workflow.log` line `Fetch summary: <strategy>=<count>, ...`.

## How to get to it (user POV)

Automatic step of every run after link extraction. The user sees the result as articles in the digest, or as entries in the digest's missing list.

## Driving it with run.sh

Needs `LLM_READY=yes`, or `LMSTUDIO_BASE_URL` unset. When `LMSTUDIO_BASE_URL` is set, the LM Studio preflight runs before fetching, so with LM Studio down no article is fetched. With it unset, the preflight is skipped: articles are fetched and cleaned, then each summary fails.

```bash
.claude/skills/verify-summarizer/scripts/run.sh Summarizer/Samples/google-alert-sample-2025-10-06.eml 3
E=<EVIDENCE>
ls "$E/run/articles/"
grep -E '\[fetch\] |Fetch summary|\[clean\]' "$E/run/workflow.log"
```

Proof: one `[fetch] <url>` line per attempted link, a `Fetch summary:` line, and a non-empty `NN-*.content.md` for each article that is not in the missing list. Open one `content.md` and confirm it is the article body, not a cookie or block page.

## Gotchas

- `url-to-md` was not installed on this Mac on 2026-12-06, so blocked sites go straight to Jina or fail.
- The sample articles date from 2025. A dead or paywalled link is a real failure of that link. Report it; do not swap in a friendlier URL list.
- Fetching hits the public internet. Keep `--max-articles` small.
