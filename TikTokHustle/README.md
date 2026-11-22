# TikTokHustle

Turns a TikTok collection about side hustles and fractional services into a themed content library. The output is one library organized by theme. It has no page per video. Each insight links back to the video it came from. Run it whenever you have saved enough new videos. It has no schedule.

Uses the fetch helpers in `../TikTokRecipes/tiktok_recipes.py`. Requirements: Python 3.12 or later, the `yt-dlp` CLI, `ffmpeg`, a local speech-to-text tool, and the `codex` CLI signed in. Each video is one `codex exec` call in a read-only sandbox, with its answer bound to a JSON schema. Run it on the Mac. TikTok blocks the sandbox.

## Transcripts

Each video's captions are downloaded first. When a video has none, its audio is downloaded and transcribed locally. The script uses the first tool it finds:

1. `mlx_whisper` (`pip install mlx-whisper`). The default model is `mlx-community/whisper-large-v3-turbo`.
2. `whisper` (`pip install openai-whisper`). The default model is `turbo`.
3. `whisper-cli` from whisper.cpp (`brew install whisper-cpp`). It needs `--stt-model` or `WHISPER_CPP_MODEL` set to a ggml `.bin` file.

The audio is saved as `cache/<id>/audio.*` and the transcript as `cache/<id>/stt.txt`, so each video is transcribed only once. `--stt-model` picks a different model. `--no-stt` skips this step.

## Run

```bash
python3 TikTokHustle/hustle_library.py 'https://www.tiktok.com/t/ZT9PkJQ37eo48-kWvqp/'
```

Options:

- `--limit N`: only the first N videos. Use this to test a few videos before a full run.
- `--fetch-only`: cache metadata and captions and write `corpus.md`. Skips the LLM.
- `--reextract`: rerun the LLM on every cached video, for example after changing the prompt or the themes.
- `--model ID`: Codex model. Defaults to your Codex config.
- `--workers N`: parallel `codex exec` calls (default 4).
- `--cookies-from-browser chrome`, `--out DIR`: same as TikTokRecipes.

Re-runs reuse the cache. Only new videos are fetched and sent to the LLM. A video whose transcript was added after its last extraction is sent again. A run stopped with Ctrl-C records no failures, so the next run picks up the videos it didn't finish.

## Output

```
runs/<collection>/
├── library/
│   ├── index.md        # themes with insight counts
│   ├── <theme>.md      # insights grouped by kind: tactics, frameworks, warnings, examples, claims
│   └── library.json    # every insight as data
├── corpus.md           # every description and transcript in one file, for editing passes
└── cache/<id>/         # video.info.json, captions or audio.* + stt.txt, extracted.json, extract_failed.txt
```

`runs/` is gitignored.

## Themes and kinds

The themes are listed in `THEMES` at the top of `hustle_library.py`. Edit that list, then run with `--reextract`.

Each insight is one of these kinds:

- tactic: a concrete action
- framework: a model or way of thinking
- warning: a mistake to avoid
- example: a story or case
- claim: an income or result figure the creator asserts. Verify it before you repeat it.

Videos with no advice about side hustles or solo service work are counted as not relevant and left out.
