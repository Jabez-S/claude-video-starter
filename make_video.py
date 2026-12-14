"""Make a video from a topic and your notes:  story -> storyboard -> audio -> frames -> video.

  python make_video.py "How noise-cancelling headphones work" --notes notes.md
  python make_video.py "..." --notes notes.md --to storyboard     # stop and review the JSON
  python make_video.py --project out/<folder> --from frames       # redo from a step after editing
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

from videomaker import frames, llm, stitch, voice, writer
from videomaker.formats import FORMATS

STEPS = ["story", "storyboard", "audio", "frames", "video"]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50] or "video"


def first_missing(folder: Path) -> str:
    """Where an interrupted project should continue."""
    if not (folder / "story.json").exists():
        return "story"
    if not (folder / "storyboard.json").exists():
        return "storyboard"
    if not (folder / "audio" / "durations.json").exists():
        return "audio"
    board = read_json(folder / "storyboard.json")
    if any(not (folder / "frames" / f"{s['beat']:03d}.png").exists() for s in board["scenes"]):
        return "frames"
    return "video"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("topic", nargs="?", help="what the video is about")
    ap.add_argument("--notes", help="a text or markdown file with the facts (strongly recommended)")
    ap.add_argument("--format", choices=list(FORMATS), default="short")
    ap.add_argument("--engine", choices=["auto", "cli", "api"], default="auto",
                    help="cli = Claude Code (claude -p), api = Anthropic SDK; auto picks the CLI if installed")
    ap.add_argument("--model", help="Claude model (default: Claude Code's own, or claude-opus-5-5 on the API)")
    ap.add_argument("--project", help="an existing project folder to continue or redo")
    ap.add_argument("--from", dest="start", choices=STEPS, help="first step to (re)run")
    ap.add_argument("--to", dest="stop", choices=STEPS, default="video", help="last step to run")
    ap.add_argument("--out", default="out", help="where new projects go (default: out/)")
    args = ap.parse_args()

    if args.project:
        folder = Path(args.project)
        if not (folder / "project.json").exists():
            ap.error(f"{folder} is not a project folder (no project.json)")
        meta = read_json(folder / "project.json")
        start = args.start or first_missing(folder)
    else:
        if not args.topic:
            ap.error("give a topic, or --project to continue one")
        notes = Path(args.notes).read_text(encoding="utf-8") if args.notes else ""
        folder = Path(args.out) / f"{date.today():%Y-%m-%d}-{slug(args.topic)}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "notes.md").write_text(notes, encoding="utf-8")
        meta = {"topic": args.topic, "format": args.format}
        write_json(folder / "project.json", meta)
        start = "story"
    fmt = meta["format"]
    notes = (folder / "notes.md").read_text(encoding="utf-8") if (folder / "notes.md").exists() else ""
    steps = STEPS[STEPS.index(start): STEPS.index(args.stop) + 1]
    if not steps:
        ap.error("--to comes before --from")
    if not notes.strip() and "story" in steps:
        print("Note: no --notes given. Claude writes from general knowledge only; check every fact.")

    print(f"Project: {folder}  ({fmt})")
    try:
        for step in steps:
            print(f"[{step}]")
            if step == "story":
                write_json(folder / "story.json", writer.write_story(meta["topic"], notes, fmt, args.engine, args.model))
            elif step == "storyboard":
                story = read_json(folder / "story.json")
                write_json(folder / "storyboard.json", writer.make_storyboard(story, notes, fmt, args.engine, args.model))
            elif step == "audio":
                voice.make_audio(read_json(folder / "storyboard.json"), folder)
            elif step == "frames":
                frames.make_frames(read_json(folder / "storyboard.json"), read_json(folder / "story.json"), fmt, folder)
            elif step == "video":
                stitch.make_video(read_json(folder / "storyboard.json"), fmt, folder)
    except (llm.LLMError, RuntimeError, ValueError, FileNotFoundError) as e:
        print(f"Stopped at {step}: {e}", file=sys.stderr)
        return 1
    if args.stop != "video":
        print(f"Stopped after {args.stop}. Edit the JSON if you like, then:\n"
              f"  python make_video.py --project {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
