#!/usr/bin/env python3
"""Turn a TikTok collection about side hustles and fractional services into a themed content library.

Stage 1 (fetch) caches each video's metadata and captions via the yt-dlp CLI. A video with no captions has its
audio downloaded and transcribed by a local speech-to-text model (mlx_whisper, whisper, or whisper.cpp).
Stage 2 (extract) asks the Codex CLI (`codex exec`) for the reusable insights in each video, tagged by theme.
Stage 3 (render) groups every insight by theme into library/, with a link back to its source video.
It also writes corpus.md, every description and transcript in one file, for editing passes by hand or by Claude.

Reuses the fetch helpers in ../TikTokRecipes/tiktok_recipes.py.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "TikTokRecipes"))
from tiktok_recipes import (  # noqa: E402
    fetch_video, list_videos, log, pick_transcript, resolve_url, slugify, yt_dlp,
)

CODEX_TIMEOUT = 600
STT_TIMEOUT = 900
# Default model per backend. whisper.cpp has no default: set WHISPER_CPP_MODEL to a ggml .bin file.
STT_MODELS = {"mlx_whisper": "mlx-community/whisper-large-v3-turbo", "whisper": "turbo"}


def stt_backend() -> str | None:
    for name in ("mlx_whisper", "whisper", "whisper-cli"):
        if shutil.which(name):
            return name
    return None


def transcribe_audio(folder: Path, url: str, cookies: str | None, backend: str, model: str | None) -> str:
    """Download the video's audio and run it through a local speech-to-text model. Caches the text in stt.txt."""
    stt = folder / "stt.txt"
    if stt.exists():
        return stt.read_text()
    audio = next(folder.glob("audio.*"), None)
    if not audio:
        yt_dlp(["-f", "bestaudio/best", "-o", str(folder / "audio.%(ext)s"), "--", url], cookies)
        audio = next(folder.glob("audio.*"), None)
        if not audio:
            raise RuntimeError("audio download failed")
    with tempfile.TemporaryDirectory() as tmp:
        if backend == "whisper-cli":
            ggml = model or os.environ.get("WHISPER_CPP_MODEL")
            if not ggml:
                raise RuntimeError("whisper-cli needs --stt-model or WHISPER_CPP_MODEL (a ggml .bin file)")
            wav = Path(tmp) / "audio.wav"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(audio), "-ar", "16000", "-ac", "1", str(wav)],
                           check=True, timeout=STT_TIMEOUT)
            cmd = ["whisper-cli", "-m", ggml, "-f", str(wav), "-otxt", "-of", str(Path(tmp) / "audio"), "-np"]
        elif backend == "mlx_whisper":
            cmd = ["mlx_whisper", str(audio), "--model", model or STT_MODELS[backend],
                   "--output-format", "txt", "--output-dir", tmp]
        else:
            cmd = ["whisper", str(audio), "--model", model or STT_MODELS[backend],
                   "--output_format", "txt", "--output_dir", tmp]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=STT_TIMEOUT)
        out = next(Path(tmp).glob("*.txt"), None)
        if result.returncode != 0 or not out:
            raise RuntimeError((result.stderr.strip().splitlines() or [f"{backend} failed"])[-1])
        text = " ".join(out.read_text().split())
    stt.write_text(text)
    return text

THEMES = {
    "positioning-niche": "Positioning and niche",
    "offers-packaging": "Offers and packaging",
    "pricing": "Pricing",
    "lead-generation": "Lead generation",
    "sales": "Sales conversations and closing",
    "content-audience": "Content and audience building",
    "delivery-retention": "Delivery and client retention",
    "operations-tools": "Operations, systems, and tools",
    "money-mindset": "Money, risk, and mindset",
    "hustle-ideas": "Side hustle ideas",
    "other": "Other",
}
KINDS = ["tactic", "framework", "warning", "example", "claim"]

SCHEMA = {
    "type": "object", "required": ["relevant", "insights"], "additionalProperties": False,
    "properties": {
        "relevant": {"type": "boolean"},
        "insights": {"type": "array", "items": {
            "type": "object", "required": ["theme", "kind", "insight", "detail"], "additionalProperties": False,
            "properties": {
                "theme": {"type": "string", "enum": list(THEMES)},
                "kind": {"type": "string", "enum": KINDS},
                "insight": {"type": "string"},
                "detail": {"type": "string"},
            }}},
    }}


class Interrupted(Exception):
    """codex exec was stopped by a signal (for example Ctrl-C), so its failure says nothing about the video."""


def codex_json(prompt: str, model: str | None) -> dict:
    """Run one `codex exec` with no tools needed: read-only sandbox, empty working folder, schema-bound answer."""
    with tempfile.TemporaryDirectory() as tmp:
        schema, answer = Path(tmp) / "schema.json", Path(tmp) / "answer.json"
        schema.write_text(json.dumps(SCHEMA))
        cmd = ["codex", "exec", "--skip-git-repo-check", "--ephemeral", "--sandbox", "read-only",
               "--cd", tmp, "--output-schema", str(schema), "-o", str(answer)]
        if model:
            cmd += ["-m", model]
        result = subprocess.run(cmd + ["-"], input=prompt, capture_output=True, text=True, timeout=CODEX_TIMEOUT)
        # A signal kill shows as a negative code, a shell-style 130, or codex reporting the turn was interrupted.
        if result.returncode < 0 or result.returncode == 130 or "interrupted" in result.stderr.lower():
            raise Interrupted(f"codex exec stopped (exit {result.returncode})")
        if result.returncode != 0 or not answer.exists():
            raise RuntimeError((result.stderr.strip().splitlines() or ["codex exec failed"])[-1])
        return json.loads(answer.read_text())

PROMPT = """You extract reusable business advice from a TikTok video's description and spoken transcript.
The reader is a solo fractional executive and advisor who wants material for his own content and practice.

Set relevant to false when the video gives no advice about side hustles, freelancing, consulting, fractional work,
or running a solo service business. Then return no insights.

Otherwise return each distinct piece of advice as one insight:
- insight: one sentence in your own words, stating the advice so it stands alone without the video.
- detail: how to apply it, with any steps, numbers, scripts, or examples the video states. Empty if none.
- kind: tactic (a concrete action), framework (a model or way of thinking), warning (a mistake to avoid),
  example (a story or case), claim (an income or result the creator asserts; state it as their claim).
- theme: one of {themes}.
Do not invent numbers or steps the text does not state. Skip greetings, hype, and calls to follow.
Return at most 8 insights.

Creator: @{uploader}
Title: {title}
Description: {description}
Transcript ({source}):
{transcript}
"""


def video_url(info: dict) -> str:
    return info.get("webpage_url") or f"https://www.tiktok.com/@{info.get('uploader')}/video/{info.get('id')}"


def render_corpus(videos: list[tuple[dict, str, str]]) -> str:
    parts = ["# Corpus\n\nEvery description and transcript, in collection order.\n"]
    for info, transcript, source in videos:
        parts.append(f"## {info.get('title') or info.get('id')}\n\n@{info.get('uploader')} · {video_url(info)}\n\n"
                     f"**Description:** {info.get('description') or '(none)'}\n\n"
                     f"**Transcript ({source}):**\n\n{transcript or '(none)'}\n")
    return "\n".join(parts)


def render_library(out: Path, items: list[dict], counts: dict) -> None:
    lib = out / "library"
    lib.mkdir(exist_ok=True)
    for old in lib.glob("*.md"):
        old.write_text("")  # emptied, not deleted, so a theme that drops to zero does not leave stale content
    index = ["# Content library\n",
             f"{counts['insights']} insights from {counts['relevant']} relevant videos. "
             f"{counts['irrelevant']} videos had no relevant advice. {counts['failed']} failed extraction.\n"]
    for key, name in THEMES.items():
        group = [i for i in items if i["theme"] == key]
        if not group:
            continue
        index.append(f"- [{name}]({key}.md): {len(group)}")
        lines = [f"# {name}\n"]
        for kind in KINDS:
            subset = [i for i in group if i["kind"] == kind]
            if not subset:
                continue
            lines.append(f"## {kind.capitalize()}s\n")
            for i in subset:
                lines.append(f"- **{i['insight']}** ([@{i['creator']}]({i['url']}))")
                if i["detail"]:
                    lines.append(f"  {i['detail']}")
            lines.append("")
        (lib / f"{key}.md").write_text("\n".join(lines))
    (lib / "index.md").write_text("\n".join(index) + "\n")
    (lib / "library.json").write_text(json.dumps(items, indent=2, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("url", help="TikTok collection URL (short /t/ links work)")
    parser.add_argument("--out", type=Path, help="output folder (default TikTokHustle/runs/<collection>)")
    parser.add_argument("--limit", type=int, help="only the first N videos")
    parser.add_argument("--model", help="Codex model (default: your Codex config)")
    parser.add_argument("--workers", type=int, default=4, help="parallel codex exec calls (default 4)")
    parser.add_argument("--stt-model", help="speech-to-text model for videos without captions")
    parser.add_argument("--no-stt", action="store_true", help="skip audio download and transcription")
    parser.add_argument("--cookies-from-browser", dest="cookies", help="for example chrome")
    parser.add_argument("--fetch-only", action="store_true", help="cache metadata and captions, write corpus.md, skip the LLM")
    parser.add_argument("--reextract", action="store_true", help="rerun the LLM on every cached video")
    args = parser.parse_args()

    url = resolve_url(args.url)
    out = args.out or HERE / "runs" / slugify(url.rstrip("/").split("/")[-1])
    cache = out / "cache"
    cache.mkdir(parents=True, exist_ok=True)

    entries = list_videos(url, args.cookies).get("entries") or []
    if args.limit:
        entries = entries[:args.limit]
    log(f"listed {len(entries)} videos from {url}")

    videos = []
    backend = None if args.no_stt else stt_backend()
    for entry in entries:
        folder = cache / str(entry["id"])
        if not (folder / "video.info.json").exists():
            try:
                fetch_video(entry.get("url") or entry["webpage_url"], folder, args.cookies)
                log(f"fetch {entry['id']}")
            except Exception as exc:
                log(f"FAILED fetch {entry['id']}: {exc}")
                continue
        info = json.loads((folder / "video.info.json").read_text())
        transcript, source = pick_transcript(folder)
        if not transcript and not args.no_stt:
            if backend is None:
                log("no captions and no speech-to-text tool found (mlx_whisper, whisper, whisper-cli); "
                    "install one or pass --no-stt")
                backend = ""
            if backend:
                try:
                    transcript = transcribe_audio(folder, video_url(info), args.cookies, backend, args.stt_model)
                    source = f"speech-to-text {backend}"
                    log(f"stt {entry['id']}: {len(transcript)} chars")
                except Exception as exc:
                    log(f"FAILED stt {entry['id']}: {exc}")
        videos.append((info, transcript, source))
    (out / "corpus.md").write_text(render_corpus(videos))
    log(f"wrote corpus.md with {len(videos)} videos")
    if args.fetch_only:
        return

    if not shutil.which("codex"):
        raise SystemExit("codex CLI not found on PATH")

    def extract(video: tuple[dict, str, str]) -> None:
        info, transcript, source = video
        folder = cache / str(info["id"])
        saved, failed = folder / "extracted.json", folder / "extract_failed.txt"
        stt = folder / "stt.txt"
        # A transcript added after the last attempt means that attempt saw less text, so try again.
        stale = stt.exists() and any(p.exists() and stt.stat().st_mtime > p.stat().st_mtime for p in (saved, failed))
        if not args.reextract and not stale and (saved.exists() or failed.exists()):
            return
        try:
            result = codex_json(PROMPT.format(
                themes=", ".join(THEMES), uploader=info.get("uploader") or "unknown",
                title=info.get("title") or "", description=info.get("description") or "(none)",
                transcript=transcript or "(none)", source=source), args.model)
            saved.write_text(json.dumps(result, indent=2, ensure_ascii=False))
            failed.unlink(missing_ok=True)
            log(f"extract {info['id']}: {len(result['insights'])} insights")
        except Interrupted as exc:
            log(f"skipped extract {info['id']}: {exc}; it will run again next time")
        except Exception as exc:
            if not saved.exists():
                failed.write_text(str(exc))
            log(f"FAILED extract {info['id']}: {exc}")

    pool = ThreadPoolExecutor(max_workers=max(1, args.workers))
    try:
        list(pool.map(extract, videos))
    except KeyboardInterrupt:
        pool.shutdown(wait=False, cancel_futures=True)
        raise SystemExit("interrupted; rerun to finish the remaining videos")
    pool.shutdown()

    items, counts = [], {"relevant": 0, "irrelevant": 0, "failed": 0, "insights": 0}
    for info, transcript, source in videos:
        folder = cache / str(info["id"])
        saved = folder / "extracted.json"
        if not saved.exists():
            counts["failed"] += 1
            continue
        result = json.loads(saved.read_text())
        if not result["relevant"] or not result["insights"]:
            counts["irrelevant"] += 1
            continue
        counts["relevant"] += 1
        for insight in result["insights"]:
            items.append({**insight, "creator": info.get("uploader") or "unknown", "url": video_url(info),
                          "video_id": str(info["id"])})
    counts["insights"] = len(items)
    render_library(out, items, counts)
    log(f"library: {counts['insights']} insights, {counts['relevant']} relevant, "
        f"{counts['irrelevant']} not relevant, {counts['failed']} failed -> {out / 'library'}")


if __name__ == "__main__":
    main()
