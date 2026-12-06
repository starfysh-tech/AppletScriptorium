# Changelog

All notable changes to AppletScriptorium will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [5.2.0](https://github.com/starfysh-tech/AppletScriptorium/compare/v5.1.0...v5.2.0) (2026-12-06)


### Features

* **domainchecker:** add domain availability checker web tool ([430ae23](https://github.com/starfysh-tech/AppletScriptorium/commit/430ae23890f7f6d204ec1303f27bb450cfb3489b))
* **tiktokhustle:** add TikTok content library tool ([e656db6](https://github.com/starfysh-tech/AppletScriptorium/commit/e656db6599c2d0b929bb5cd5c7b66dea7fc51907))
* **tiktok:** pick recipes for a shareable shopping list ([e3a8be4](https://github.com/starfysh-tech/AppletScriptorium/commit/e3a8be4df1a2023353aa53217e5795f753a39596))
* **tiktokrecipes:** extract TikTok collection recipes into a hosted site ([c7319d8](https://github.com/starfysh-tech/AppletScriptorium/commit/c7319d860f4ad99d8cadfee468e4c3f1871eed4b))
* **tiktokrecipes:** hourly job pulls main before running ([62029c2](https://github.com/starfysh-tech/AppletScriptorium/commit/62029c217d9e093a36b4c06f16ae82b270010aee))
* **tiktokrecipes:** hourly updates, creator covers, and duplicate fixes ([ca1b207](https://github.com/starfysh-tech/AppletScriptorium/commit/ca1b20757b829284a70c8b655c143545320f9ed5))
* **tiktokrecipes:** shareable filters, AI access, and cheaper hourly runs ([fbd551e](https://github.com/starfysh-tech/AppletScriptorium/commit/fbd551e7d6230b239db357bc216f30ddccce189e))
* **tiktokrecipes:** timestamped, quiet log for troubleshooting ([e8473b1](https://github.com/starfysh-tech/AppletScriptorium/commit/e8473b15e1bb3298d3f4951056e529727b96195d))


### Bug Fixes

* apply staff review fixes across all tools ([#9](https://github.com/starfysh-tech/AppletScriptorium/issues/9)) ([2a85fd6](https://github.com/starfysh-tech/AppletScriptorium/commit/2a85fd6d33a931f6d7a87fa3021eeb681958da89))
* **Summarizer:** resolve LM Studio model at run time, fix classifier ([#7](https://github.com/starfysh-tech/AppletScriptorium/issues/7)) ([695c5d7](https://github.com/starfysh-tech/AppletScriptorium/commit/695c5d7e9cf4d9edbea4aff66652554d5521006a))
* **summarizer:** stop hardcoding repo location in templates ([a6b5525](https://github.com/starfysh-tech/AppletScriptorium/commit/a6b5525603105bc57c6001ad455088bcc7d1d4f0))
* **tiktokrecipes:** one main recipe per video and stable recipe links ([6d80502](https://github.com/starfysh-tech/AppletScriptorium/commit/6d80502cc811bb6152eec52d9cc03ccc46d377b2))
* **tiktok:** show every pick in the picked view ([71b516b](https://github.com/starfysh-tech/AppletScriptorium/commit/71b516b105f371238d1a76d62c928ec4d7e5e253))
* **verify-summarizer:** use the mail rule python ([#13](https://github.com/starfysh-tech/AppletScriptorium/issues/13)) ([d42b13d](https://github.com/starfysh-tech/AppletScriptorium/commit/d42b13de5c698c9cb5fd2a497ad6f3b7b5a70551))


### Documentation

* **commitcraft:** sync skill metadata and commit guidance ([8d83a50](https://github.com/starfysh-tech/AppletScriptorium/commit/8d83a50e1c91ed69dd9183722856f19df6a3b4f1))
* **domainchecker:** add readme and list tool in repo docs ([821a82a](https://github.com/starfysh-tech/AppletScriptorium/commit/821a82a1e2e0a8f2b04bd94c17f6323db994d975))
* reconcile setup and workflow guides ([90b1396](https://github.com/starfysh-tech/AppletScriptorium/commit/90b1396cbb5368f13d1af96ed06df62a2a4f216c))
* **tiktokrecipes:** document recipe rules, hosting, and cache files ([18eccd2](https://github.com/starfysh-tech/AppletScriptorium/commit/18eccd2b81a48f779a68612dfd503a70a85128ba))
* update for run-time model resolution ([#8](https://github.com/starfysh-tech/AppletScriptorium/issues/8)) ([85ef650](https://github.com/starfysh-tech/AppletScriptorium/commit/85ef65038b64c77ff979ea7cc23af67378bb165c))

## [Unreleased]

### Fixed

- **Summarizer:** classifier always returned NEWS because the summary JSON schema was forced
  onto the classification request; it now uses its own enum schema, so the RESEARCH /
  PRESS_RELEASE / OPINION prompts fire. The eval label metric now checks each gold
  annotation's `expected_labels` instead of a hardcoded NEWS set.
- **Summarizer:** `Summarizer/evals/` (the eval framework `cli.py eval` imports) was
  gitignored as a runtime output and missing from the repo; it is now tracked, with
  only its result folders (`evals/final-*/`) ignored.
- **Summarizer:** LM Studio requests now size `max_tokens` and article truncation to the
  context the model was actually loaded with, instead of a fixed 16k / 32k chars that
  400'd on any smaller window.
- **Summarizer evals:** metrics now score what they claim — labels must equal the gold
  set, actionability must be an allowed category and match the annotation, tags must be
  exactly one allowed emoji in a single bracket group, `article_type_correct` compares the
  classifier's result (recorded on summaries as `article_type`, `None` when classification
  failed and the NEWS fallback ran), a CONCERN on an article that has one is checked for
  grounding in the article text (articles annotated as having none still reject any real
  concern), comma-formatted numbers are not split, and consistency compares bullet bodies
  only. Runner uses `~/.lmstudio/bin/lms`, rejects `runs < 1`, and reports success per
  attempt. Gold articles are matched by the pipeline's filename slug across all run
  directories instead of a title-prefix search of the newest one.

### Changed

- **Summarizer:** LM Studio model is resolved at run time — `--model` override, else a
  preferred model that is loaded, else whatever is loaded, else the first preferred model
  that is downloaded (`LMSTUDIO_PREFERRED_MODELS`, default `qwen/qwen3.5-9b,zai-org/glm-4.6v-flash`).
  `LMSTUDIO_MODEL` is now an optional pin. `LMSTUDIO_REASONING_EFFORT` (default `none`)
  is sent on every request so thinking models answer in seconds instead of minutes.

- **Docs:** `README.md`, `CLAUDE.md`, `docs/SETUP.md`, `docs/TROUBLESHOOTING.md` and
  `.env.template` updated for run-time model resolution — `LMSTUDIO_MODEL` is no longer
  required, `LMSTUDIO_PREFERRED_MODELS` / `LMSTUDIO_REASONING_EFFORT` / `LMSTUDIO_MAX_TOKENS`
  documented, the removed "model not configured" error replaced with the two errors the
  code now raises, and the documented `LMSTUDIO_TIMEOUT` default corrected to 180.0.

### Removed

- **CommitCraft:** Extracted to its own repository and repackaged as a Claude Code plugin.
  It now lives in the [nautilai](https://github.com/starfysh-tech/nautilai) marketplace —
  install with `/plugin marketplace add starfysh-tech/nautilai` and
  `/plugin install commitcraft@nautilai`. The `CommitCraft/` directory retains a pointer
  README only.

## [5.1.0](https://github.com/starfysh-tech/AppletScriptorium/compare/v5.0.0...v5.1.0) (2026-02-23)


### Features

* **commitcraft:** add gitleaks GitHub Actions CI workflow setup ([65f2596](https://github.com/starfysh-tech/AppletScriptorium/commit/65f2596c24f4037ded289ed4827c290daeb64e7e))
* **commitcraft:** multi-ecosystem support ([#4](https://github.com/starfysh-tech/AppletScriptorium/issues/4)) ([96807f2](https://github.com/starfysh-tech/AppletScriptorium/commit/96807f2894b69c9071ea9cdfc9da7c862d364729))

## [Unreleased]

## [5.0.0] - 2026-02-23
### Added
- **Summarizer:** add trafilatura extractor with shared quality module
- **Summarizer:** multi-model eval system with corpus caching
- **Summarizer:** improve LLM consistency with debug logging and better prompts
- **CommitCraft:** Skill-based architecture with 6 workflows (commit, push, pr, release, setup, check)
- **CommitCraft:** GitHub issue validation with branch-based tracking
- **CommitCraft:** PR creation workflow with issue linking and draft support
- **CommitCraft:** Interactive 7-component tooling setup (commitlint, gitleaks, pre-commit, signing, release-please, CI, branch protection)
- **CommitCraft:** 7 configuration templates for tooling setup

### Changed
- Document SwiftHAL v2.1 across repository
- **Summarizer:** add Patient Reported Outcome sample for evals
- backfill CHANGELOG with missing commits
- **Summarizer:** convert tag format to emoji-only
- **Summarizer:** relax validation and remove prompt examples
- **CommitCraft:** Migrate to skill architecture (BREAKING: re-run `./commitcraft-install.sh`)
- **CommitCraft:** Install location → `~/.claude/skills/commitcraft/`
- **CommitCraft:** Invocation → `/commitcraft [commit|push|pr|release|setup|check]`
- **CommitCraft:** Remove emoji prefixes and attribution footers from commits
- **CommitCraft:** Individual `git add` per file instead of `git add -A`

### Fixed
- **Summarizer:** fix digest email UX issues (missing titles, header stats, skip single-article summary)
- **Summarizer:** fix Mail rule execution errors (missing imports, lms CLI path, model validation)
- **Summarizer:** handle None values in digest rendering

### Removed
- **CommitCraft:** `commitcraft-analyze.sh`, old command .md files, shell-aliases, gitignore-snippet, docs/

## [4.2.0] - 2025-11-08
### Added
- **SwiftHAL:** Halstead complexity metrics analyzer with visual TUI
- **SwiftHAL:** Risk distribution histogram and architecture hotspots
- **SwiftHAL:** ArgumentParser CLI with JSON/table/summary formats
- **SwiftHAL:** Binary release (18MB) with macOS 13+ support

### Changed
- **SwiftHAL:** Swift tools version 6.2 → 5.9 for CI compatibility
- **SwiftHAL:** CI runner macos-13 → macos-latest

## [4.1.0] - 2025-10-24
### Added
- **SegmentSalmon:** M3U8/HLS video stream downloader with concurrent downloads and smart retry logic

### Changed
- Add CHANGELOG.md following Keep a Changelog standard with complete backfill of all 12 releases
- Improve release notes format with concise GitHub releases and detailed changelog
- Automate [Unreleased] section maintenance via /commitcraft-push and /commitcraft-release

## [4.0.1] - 2025-10-24
### Changed
- Restructured README for developer-first experience with complexity indicators
- Added Philosophy section explaining Larry Wall's three great virtues
- Balanced tool coverage across Summarizer, ExtensionAuditor, and CommitCraft

## [4.0.0] - 2025-10-24
### Added
- **CommitCraft:** Automated release workflow with semantic versioning and GitHub integration
- **CommitCraft:** Development workflow enhancement toolkit with AI-assisted commits and security scanning
- **ExtensionAuditor:** Chrome extension security scanner with CRXplorer compatibility

### Changed
- **CommitCraft:** Simplified architecture to 2-tier system (BREAKING: re-run `./commitcraft-install.sh`)
- Removed per-repo setup requirement - commands work in all repos after single install
- Comprehensive documentation overhaul with strategy/goals sections

### Removed
- **CommitCraft:** `commitcraft-init.sh` per-repo installer
- **CommitCraft:** `post-checkout` hook for git-based discovery

## [3.1.0] - 2025-10-22
### Added
- **Setup:** Interactive Python selection with user-friendly UI and dependency verification
- LLM-based cross-article insights for digest generation
- Bullet validation with retry for consistent summary structure

### Changed
- Improved executive summary with better decimal preservation
- Publisher metadata fallback for articles without title sources
- Increased word limit to 40 for complete findings

### Fixed
- Test suite alignment (9 test failures resolved)
- Documentation accuracy for dependencies and SMTP configuration

## [3.0.0] - 2025-10-20
### Added
- Binary content detection and URL transformation for PDFs/EPUBs
- Topic threading through complete pipeline (AppleScript to email subject)
- Emoji indicators for Tactical Win tags
- LM Studio error diagnostics with prompt size logging

### Changed
- **Summarizer:** Binary content now transforms to HTML (BREAKING: .env uses SMTP_* variables)
- Mail rule simplified to subject-only filtering (removed From requirement)
- Tag normalization with case-insensitive regex
- Ollama health detection and auto-recovery after timeouts
- Replaced UI automation with direct SMTP email delivery (BREAKING: requires SMTP credentials)

### Removed
- Debug files and .env.example to prevent accidental commits

## [2.3.2] - 2025-10-15
### Fixed
- Minor improvements

## [2.3.1] - 2025-10-15
### Changed
- Audit and correct documentation for accuracy
- Fix npm package name references
- Update workflow diagram to reflect current architecture
- Remove obsolete test scripts

## [2.3.0] - 2025-10-15
### Added
- Jina API key acquisition instructions via browserling.com

### Changed
- **Fetcher:** Replace Playwright with url-to-md/Jina fallback (BREAKING: removes Crawlee dependency)
- Implement dual-cache architecture for HTML/Markdown
- Add Markdown cleanup and validation helpers

### Fixed
- **Mail rule:** Dynamic subject line extraction
- Window verification error after successful email send

## [2.2.0] - 2025-10-14
### Added
- User workflow guide with visual diagram
- Workflow diagram (PNG and Mermaid source)
- SUMMARY_PROMPT_TEMPLATE constant in config.py

### Changed
- Reorganized documentation into `docs/` directory
- Made summary prompt topic-agnostic
- Simplified _build_prompt() function

## [2.1.0] - 2025-10-14
### Changed
- Streamlined documentation to eliminate duplication (11% reduction)
- Consolidated MAIL_RULE_SETUP.md into SETUP.md
- Focused README on landing page essentials
- Created dedicated TROUBLESHOOTING.md
- Switched default model from granite4:tiny-h to qwen3:latest

### Removed
- MAIL_RULE_SETUP.md (merged into other docs)

## [2.0.1] - 2025-10-14
### Fixed
- Reverted UV migration - Mail automation requires pip's --user flag
- UV compatibility issues with system Python
- Permission errors with UV's --system flag

## [2.0.0] - 2025-10-14
### Added
- UV package manager support for faster installs (later reverted in v2.0.1)

### Changed
- Removed all backward compatibility for PRO_ALERT_* variables (BREAKING: must use ALERT_* variables)
- Improved validate.sh with progress indicators

### Fixed
- validate.sh now continues on failures (removed set -e)

## [1.0.0] - 2025-10-14
### Added
- Initial release of Google Alert Intelligence framework
- Automated setup with install.sh
- Interactive Mail rule configuration
- Validation script with 10 comprehensive checks
- Template system for Mail rule scripts
- Centralized configuration in config.py
- Article fetching with Crawlee/Playwright for bot-protected sites
- Content extraction with readability-lxml
- Ollama integration for LLM-based summarization
- HTML and text digest rendering
- SMTP email delivery
- Scheduled execution via cron
- Comprehensive documentation (README, SETUP, TROUBLESHOOTING, CLAUDE, AGENTS)
- Pytest test suite with 21 tests
- Fixture-based testing with sample emails
- Topic-agnostic framework (works with any Google Alert)

### Changed
- Rebranded from "PRO Alert Summarizer" to "Google Alert Intelligence"
- Environment variables: PRO_ALERT_* → ALERT_* (with backward compatibility)
- Script names: run_pro_alert.sh → run_alert.sh
- AppleScript: process-pro-alert.scpt → process-alert.scpt
- Config file: ~/.pro-alert-env → ~/.alert-env

[unreleased]: https://github.com/starfysh-tech/AppletScriptorium/compare/v5.0.0...HEAD
[5.0.0]: https://github.com/starfysh-tech/AppletScriptorium/compare/v4.2.0...v5.0.0
[4.2.0]: https://github.com/starfysh-tech/AppletScriptorium/releases/tag/v4.2.0
[4.1.0]: https://github.com/starfysh-tech/AppletScriptorium/compare/v4.0.1...v4.1.0
[4.0.1]: https://github.com/starfysh-tech/AppletScriptorium/compare/v4.0.0...v4.0.1
[4.0.0]: https://github.com/starfysh-tech/AppletScriptorium/compare/v3.1.0...v4.0.0
[3.1.0]: https://github.com/starfysh-tech/AppletScriptorium/compare/v3.0.0...v3.1.0
[3.0.0]: https://github.com/starfysh-tech/AppletScriptorium/compare/v2.3.2...v3.0.0
[2.3.2]: https://github.com/starfysh-tech/AppletScriptorium/compare/v2.3.1...v2.3.2
[2.3.1]: https://github.com/starfysh-tech/AppletScriptorium/compare/v2.3.0...v2.3.1
[2.3.0]: https://github.com/starfysh-tech/AppletScriptorium/compare/v2.2.0...v2.3.0
[2.2.0]: https://github.com/starfysh-tech/AppletScriptorium/compare/v2.1.0...v2.2.0
[2.1.0]: https://github.com/starfysh-tech/AppletScriptorium/compare/v2.0.1...v2.1.0
[2.0.1]: https://github.com/starfysh-tech/AppletScriptorium/compare/v2.0.0...v2.0.1
[2.0.0]: https://github.com/starfysh-tech/AppletScriptorium/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/starfysh-tech/AppletScriptorium/releases/tag/v1.0.0
