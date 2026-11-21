# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AppletScriptorium is a macOS automation framework that uses AppleScript, shell scripts, and Python to build tools that automate local workflows.

**Current Tools:**
- **Summarizer**: Monitors Mail.app for Google Alerts on any topic, extracts article links, fetches pages, summarizes with local LLM (LM Studio or Ollama), generates intelligent email digests. Mail rule conditions handle all topic filtering—code is generic.
- **ExtensionAuditor**: Scans Chrome extensions from local profile, enriches with Chrome Web Store data, generates CRXplorer-compatible CSV reports for security analysis.
- **SegmentSalmon**: High-performance M3U8/HLS video stream downloader with concurrent segment downloading, smart retry logic, and lossless FFmpeg concatenation.
- **SwiftHAL**: Halstead complexity metrics analyzer for Swift code with visual TUI, architecture insights, and CI/CD integration.
- **DomainChecker**: Local Flask web UI that checks which TLDs are taken for a name via DNS, HTTP, and whois.
- **TikTokRecipes**: Extracts recipes from a TikTok collection (descriptions, captions, linked recipe pages) via yt-dlp and LM Studio, into Markdown and a website on Cloudflare Pages (https://tt-recipes.pages.dev/) that a launchd agent rebuilds hourly.
- **TikTokHustle**: Turns a TikTok collection about side hustles and fractional services into a themed content library. Captions via yt-dlp, local speech-to-text for videos without captions, insights extracted with `codex exec`.

This file primarily documents Summarizer development patterns. For ExtensionAuditor usage, see `ExtensionAuditor/README.md`. For SegmentSalmon usage, see `SegmentSalmon/README.md`. For DomainChecker usage, see `DomainChecker/README.md`. For TikTokRecipes usage, see `TikTokRecipes/README.md`. For TikTokHustle usage, see `TikTokHustle/README.md`.

## Architecture

### Pipeline Flow
1. **Alert Capture** — Mail rule saves triggering message (automated) OR `fetch-alert-source.applescript` captures inbox message with optional subject filter (manual CLI)
2. **Link Extraction** (`link_extractor.py`) — Parses email HTML, extracts article URLs with metadata
3. **Article Fetching** (`article_fetcher.py` + `urltomd_fetcher.py`) — HTTP fetcher with Markdown fallbacks (url-to-md / Jina) for protection bypass; parallel processing (max 5 workers)
4. **Content Cleaning** (`content_cleaner.py`) — Converts HTML to Markdown with trafilatura, falling back to readability-lxml + markdownify
5. **Summarization** (`summarizer.py`) — Classifies the article type, then calls LM Studio (Ollama optional fallback) for a 4-bullet summary
6. **Digest Rendering** (`digest_renderer.py`) — Generates HTML and plaintext email digests with executive summary and cross-article insights
7. **SMTP Email Delivery** (`cli.py:send_digest_via_smtp`) — Sends digest via SMTP (replaces UI automation approach)
8. **CLI Orchestration** (`cli.py`) — Ties all steps together with logging, error handling, and parallel execution

### Module Organization
- Each tool lives in its own top-level directory (`Summarizer/`, `ExtensionAuditor/`, `SegmentSalmon/`)
- Summarizer fixtures live in `Summarizer/Samples/` and anchor regression tests
- ExtensionAuditor is a standalone script (no dependencies, cross-platform)
- SegmentSalmon is a Python script with shell wrapper for dependency management
- Future shared utilities will move to `shared/` when multiple tools need them

## Core Files Reference

### Entry Points
- `Summarizer/cli.py` — Main orchestrator, invoke with `.venv/bin/python3 -m Summarizer.cli run`
- `Summarizer/fetch-alert-source.applescript` — Captures inbox messages (manual CLI)
- `Summarizer/templates/process-alert.scpt` — Mail rule automation script

### Pipeline Modules
- `Summarizer/link_extractor.py` — `extract_links(eml_path)` → list of article dicts
- `Summarizer/article_fetcher.py` — `fetch_article(url)` → HTML string, `clear_cache()` for tests
- `Summarizer/urltomd_fetcher.py` — url-to-md CLI wrapper for Markdown fallbacks
- `Summarizer/jina_fetcher.py` — Jina Reader API wrapper as final fallback
- `Summarizer/markdown_cleanup.py` — Clean/validate Markdown from fallbacks
- `Summarizer/content_cleaner.py` — `extract_content(html)` → Markdown text
- `Summarizer/summarizer.py` — `summarize_article(article_dict)` → structured summary
- `Summarizer/digest_renderer.py` — `render_digest_html(summaries)`, `render_digest_text(summaries)`
- `Summarizer/cli.py` — `send_digest_via_smtp(eml_path, recipients)` → sends digest.eml via SMTP

### Test Fixtures
- `Summarizer/Samples/google-alert-sample-2025-10-06.eml` — Raw email source
- `Summarizer/Samples/google-alert-sample-2025-10-06-links.tsv` — Expected link extraction
- `Summarizer/tests/` — Pytest suite using fixture-based validation

### Configuration
- `Summarizer/config.py` — Central configuration (model, timeouts, domain lists, parallelism, HTTP headers)

## Development Patterns

### Python Execution
- **Always** use module invocation: `.venv/bin/python3 -m Summarizer.cli` (NOT `python3 Summarizer/cli.py`)
- Reason: Relative imports (`from .article_fetcher import ...`) require package mode
- Dependencies live in `.venv` (`python3 -m venv .venv && .venv/bin/pip install -r Summarizer/requirements.txt`); PEP 668 blocks `--user` installs on Homebrew Python

### Testing Approach
- Fixture-based: Committed samples in `Summarizer/Samples/` anchor regression tests
- Run tests: `.venv/bin/python3 -m pytest Summarizer/tests`
- Refresh fixtures: `Summarizer/refresh-fixtures.py`
- Mock external calls: `article_fetcher` has in-memory cache, call `clear_cache()` between tests

### Parallel Processing
- Fetching uses `ThreadPoolExecutor` with max 5 workers; summarization runs sequentially
- Pattern: `concurrent.futures.as_completed()` for progress tracking
- See `cli.process_articles` for the reference implementation

### AppleScript Constraints
- **Tab indentation** — AppleScript uses tabs, not spaces
- **Validation** — Run `osascript -s` to check syntax before committing
- **Python path** — `setup-mail-rule.sh` creates `.venv` and writes `.venv/bin/python3` into the Mail rule; called by full path, no activation needed

### Common Bash Commands
```bash
# Run all tests
.venv/bin/python3 -m pytest Summarizer/tests

# Test specific module
.venv/bin/python3 -m pytest Summarizer/tests/test_link_extractor.py -v

# Refresh fixtures after parser changes
Summarizer/refresh-fixtures.py

# Parse alert and view links
.venv/bin/python3 Summarizer/clean-alert.py Summarizer/Samples/google-alert-sample-2025-10-06.eml | head

# Check AppleScript syntax
osascript -s Summarizer/templates/process-alert.scpt

# Validate venv packages
.venv/bin/python3 -m pip list | grep -E "beautifulsoup4|httpx|readability"
```

## Key Technical Details

### Mail Rule Automation
- Event-driven: processes alerts immediately when they arrive (any Google Alert topic)
- Mail rule conditions (ALL must be met):
  - Subject contains `Google Alert -`
  - From contains `googlealerts-noreply@google.com`
- AppleScript (`process-alert.scpt`) saves triggering message, runs Python pipeline with `--smtp-send` flag
- SMTP email delivery: Uses credentials from `.env` file (SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM_EMAIL)
- No UI automation or special permissions required—direct SMTP sending via Python
- Code is topic-agnostic—Mail rule conditions do ALL filtering
- Status log: `runs/summarizer-status.log` records one line per run with metrics (timestamp, from, subject, counts, status)
- See `docs/SETUP.md` (Mail Rule Automation section) for SMTP setup and configuration details

### Article Fetching Strategy
- Primary: httpx with user-agent headers
- Fallback chain for bot-protected sites (403/429/503 errors):
  1. `url-to-md` CLI (Markdown output with Cloudflare bypass)
  2. Jina Reader API (final fallback, requires `JINA_API_KEY` env var)
- Dual caching: HTML cache for httpx, Markdown cache for fallbacks
- Parallel processing: ThreadPoolExecutor with max 5 workers (~70% faster than sequential)
- Custom headers via `ALERT_HTTP_HEADERS_JSON` env var: `'{"example.com": {"Cookie": "session=abc"}}'`

### Summarization

**LLM Backend:**
- **Required**: LM Studio with a running server (`LMSTUDIO_BASE_URL` in `.env`)
- **Model selection** (`summarizer.resolve_lmstudio_model`), in order:
  1. `--model` CLI flag
  2. the first `LMSTUDIO_PREFERRED_MODELS` entry that is *loaded* (defaults to
     `qwen/qwen3.5-9b,zai-org/glm-4.6v-flash`; set it empty for no preference)
  3. whatever LLM is loaded
  4. the first preferred model that is *downloaded* (loaded on demand via `lms`)
  5. `LMSTUDIO_MODEL`, if still set (optional legacy pin)
- **Optional fallback**: Ollama (set `OLLAMA_ENABLED=true`)
- **Backend chain**: LM Studio (primary) → Ollama (if enabled and LM Studio fails) → Error
- **Reasoning**: `LMSTUDIO_REASONING_EFFORT` (default `none`) is sent on every
  request. Thinking costs ~20x wall-clock for a few points of accuracy on this
  task; raise `LMSTUDIO_MAX_TOKENS` if you enable it, since reasoning tokens
  come out of the completion budget.
- **Context**: requests size `max_tokens` and article truncation to the context
  the model was actually loaded with (`loaded_context_length`), so a model
  loaded with a small window truncates rather than erroring.
- Returns 4 bullets whose labels depend on the article type (`config.SUMMARY_PROMPTS`): RESEARCH uses KEY FINDING / METHODOLOGY / IMPLICATION / CONCERN, NEWS uses KEY DEVELOPMENT / TACTICAL WIN [tag] / MARKET SIGNAL [tag] / CONCERN, and PRESS_RELEASE and OPINION have their own
- Digest includes executive summary and cross-article insights
- Works with any Google Alert topic—summaries adapt to content

**LM Studio Health Detection:**
- **Timeout**: `LMSTUDIO_TIMEOUT` (seconds, default 180.0) — detects unresponsive server
- **Failure**: Falls back to Ollama if `OLLAMA_ENABLED=true`, otherwise raises error
- **Tuning**: Adjust `LMSTUDIO_TIMEOUT` in `.env` if needed

**Ollama Health Detection & Auto-Recovery** (`Summarizer/summarizer.py:_run_with_ollama`):
- **Timeout**: `OLLAMA_TIMEOUT` env var (seconds, default 120) — detects unresponsive daemon
- **Detection**: Logs `"Ollama unresponsive (timeout after <OLLAMA_TIMEOUT>s); attempting restart"`
- **Auto-restart**: Kills stuck process via `pkill -f "ollama serve"`; launchd auto-relaunches
- **Fallback**: If pkill finds no process, attempts `brew services restart ollama`; then waits up to 15s for the API
- **Retry**: Retries summarization once after restart attempt
- **Failure**: If still unresponsive, raises `SummarizerError` with clear diagnostic message
- **Tuning**: Set `OLLAMA_TIMEOUT` in `.env` if needed (e.g., slow hardware)

## Coding Conventions

- **Python**: PEP 8, 4-space indents, snake_case for functions/variables
- **Scripts**: kebab-case filenames (e.g., `fetch-alert-source.applescript`)
- **AppleScript**: Include header comments describing trigger conditions and dependencies
- **Commits**: Imperative subjects <60 chars (e.g., `summarizer: add link parser`)
- Prefer pure functions and dependency injection for testability
- Keep fixtures sanitized; never commit production emails or secrets

## Working Agreement

- **Scope discipline**: Discoveries outside the current task go to `todo.md`, not into the code. Add a one-line description under the appropriate section (Backlog for ideas, Prioritized for approved work). Do not implement without approval.
- Ship the simplest solution that works on local macOS
- Avoid premature abstractions until multiple agents need them
- Add logging, error handling, idempotency, and locking when relevant
- Document configuration requirements (env vars, subjects) in README and PRD
- Provide script usage examples or tests with each change
- Document simplifying assumptions inline or in PRD
- **Breaking changes policy**: No backward compatibility maintained—breaking changes documented in release notes only

## Common Gotchas

- **LM Studio required**: Pipeline will fail without `LMSTUDIO_BASE_URL` in `.env`. The model no longer has to be pinned — whatever is loaded is used (see Summarization above)
- **AppleScript Mail rules**: Use `.venv/bin/python3` by full path; `setup-mail-rule.sh` creates the venv and installs dependencies
- **Python imports**: Must use `-m Summarizer.cli` for relative imports to work
- **Markdown fallback cache**: `article_fetcher._CACHE_MARKDOWN` stores cleaned Markdown per URL
- **Fixture regeneration**: Run `refresh-fixtures.py` after modifying parsers, diff before committing
- **PYTHONPATH**: Only set in shell wrappers for inline scripts; NOT needed for `-m` invocation
- **System permissions**: Manual CLI usage requires Automation permission (System Settings → Privacy & Security → Automation → enable Terminal → Mail). Mail rule automation doesn't require special permissions—uses SMTP for sending
- **SMTP Configuration**: Use `SMTP_*` variables in `.env` file. Required variables: SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM_EMAIL. Gmail users must use app passwords from https://myaccount.google.com/apppasswords
- **Ollama unresponsiveness**: After extended uptime, Ollama may become stuck. Pipeline auto-detects (120s timeout) and kills/restarts it. If this fails, manually run `pkill -f "ollama serve"` (launchd will auto-restart)

## Module Integration Examples

### Article Fetching

Use `Summarizer/article_fetcher.py` in scripts or REPL sessions:

```python
from Summarizer.article_fetcher import fetch_article, FetchConfig

# Basic fetch
html = fetch_article("https://example.com/article", FetchConfig())

# With custom headers for authenticated sites
import json
import os
os.environ['ALERT_HTTP_HEADERS_JSON'] = json.dumps({
    "example.com": {"Cookie": "session=abc"}
})
html = fetch_article("https://example.com/article", FetchConfig())
```

**Key points:**
- Dual caching: `_CACHE_HTML` for httpx, `_CACHE_MARKDOWN` for fallbacks
- Call `article_fetcher.clear_cache()` in tests to reset both caches
- Automatic Markdown fallback (url-to-md → Jina) on 403/429/503 errors
- `get_last_fetch_outcome()` returns `FetchOutcome` with strategy/format/duration metadata
- Custom headers via `ALERT_HTTP_HEADERS_JSON` environment variable

### Content Extraction

Convert HTML to clean Markdown:

```python
from pathlib import Path
from Summarizer.content_cleaner import extract_content

html = Path('Summarizer/Samples/articles/pro-diction-models.html').read_text(encoding='utf-8')
markdown = extract_content(html)
print(markdown.splitlines()[0])  # First line
```

### Summary Generation

Summarize one article with the configured backend:

```python
from Summarizer.summarizer import summarize_article, SummarizerConfig
from Summarizer.content_cleaner import extract_content

article = {
    "title": "Article Title",
    "url": "https://example.com/article",
    "content": extract_content(html),
}
summary = summarize_article(article, SummarizerConfig())
```

Requires the LM Studio server (`LMSTUDIO_BASE_URL` in `.env`).

### Digest Assembly

Generate HTML and plaintext digests:

```python
from Summarizer.digest_renderer import render_digest_html, render_digest_text

summaries = [
    {
        "title": "Article Title",
        "url": "https://example.com",
        "summary": [
            {"type": "bullet", "text": "**KEY FINDING**: Main insight"},
        ],
        "model": "qwen3:latest",
    }
]

html = render_digest_html(summaries)
text = render_digest_text(summaries)
```

### SMTP Email Sending

Send digest emails via SMTP:

```python
from pathlib import Path
from Summarizer.cli import send_digest_via_smtp

# Requires .env file with SMTP_USERNAME, SMTP_PASSWORD, SMTP_HOST, SMTP_PORT, SMTP_FROM_EMAIL
eml_path = Path("runs/alert-20251020-091257/digest.eml")
send_digest_via_smtp(eml_path, ["recipient@example.com"])
```

Requires `.env` configuration with SMTP credentials.

## Fixture Management

### Refreshing Test Fixtures

When parser logic changes:

```bash
# Rebuild from committed .eml file
Summarizer/refresh-fixtures.py

# Or generate to temp files for diffing
Summarizer/refresh-fixtures.py \
  --links /tmp/alert-links.tsv \
  --links-json /tmp/alert-links.json \
  --html /tmp/alert.html

# Diff against committed fixtures
diff -u Summarizer/Samples/google-alert-sample-2025-10-06-links.tsv /tmp/alert-links.tsv
```

### Capturing New Fixtures

Capture fresh alert email from Mail.app inbox:

```bash
# With subject filter
osascript Summarizer/fetch-alert-source.applescript \
  Summarizer/Samples/google-alert-sample-2025-10-06.eml \
  "Medication reminder"

# Without filter (most recent inbox message)
osascript Summarizer/fetch-alert-source.applescript \
  Summarizer/Samples/google-alert-sample-2025-10-06.eml
```

**Important**: Sanitize emails before committing (remove personal info, sensitive URLs).

## Documentation Location Guide

- **Setup/Installation**: See `docs/SETUP.md`
- **Usage/CLI examples**: See `README.md`
- **Troubleshooting**: See `docs/TROUBLESHOOTING.md`
- **Mail rule configuration**: See `docs/SETUP.md` (Mail Rule Automation section)
- **This file**: Claude Code behavior guidance only
