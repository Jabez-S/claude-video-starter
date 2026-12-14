# Claude Video Starter

Turn a topic and a page of notes into a narrated, captioned video, for a YouTube Short (9:16) or a
regular 16:9 video. Claude writes the story and directs the storyboard. Your computer draws the
frames, reads the narration aloud and stitches the video together. No image or video generation
models are involved.

```
topic + your notes
   │
   ├─ 1. story        Claude writes the narration, split into beats (one beat = one picture)
   ├─ 2. storyboard   Claude picks what is on screen for each beat: headline, number, list, comparison, quote
   ├─ 3. audio        Kokoro, a free local voice, reads each beat (optional)
   ├─ 4. frames       Pillow draws one image per scene, with captions
   └─ 5. video        ffmpeg adds a slow zoom to each frame, joins them and lays the voice on top
                       → out/<date>-<topic>/video.mp4
```

Every step saves plain JSON or files in the project folder. You can stop after any step, edit the
JSON by hand, and run again from there.

## What you need

- Python 3.10 or newer
- [ffmpeg](https://ffmpeg.org/download.html) on your PATH
- Claude, in one of two ways:
  - **[Claude Code](https://claude.com/claude-code)** (`claude` on your PATH, logged in). This is the
    default and uses your Claude plan.
  - **The Anthropic API**: `pip install anthropic`, then `ant auth login` (or set `ANTHROPIC_API_KEY`).
- Optional, for the voice: Kokoro (see [Voice](#voice)). Without it you get a silent video timed for a
  voice-over.

## Setup

```bash
git clone <this repo> && cd claude-video-starter
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Quick start

**1. Render the included sample.** It needs no Claude calls, because the story and storyboard are
already written:

```bash
python make_video.py --project examples/noise-cancelling --from audio
```

The video lands in `examples/noise-cancelling/video.mp4`.

**2. Make your own.** Put the facts in a notes file, then run:

```bash
python make_video.py "How noise-cancelling headphones work" --notes examples/noise-cancelling/notes.md
python make_video.py "Why the Fed cut rates" --notes fed.md --format wide
```

A Short takes about 3 to 4 minutes end to end, mostly the two Claude calls.

## Editing and redoing a step

```bash
python make_video.py "My topic" --notes notes.md --to storyboard    # stop after the storyboard
# ...edit out/<folder>/story.json or storyboard.json...
python make_video.py --project out/<folder>                          # continue where it stopped
python make_video.py --project out/<folder> --from frames            # redo from a given step
```

| Step | Reads | Writes |
|---|---|---|
| `story` | topic, `notes.md` | `story.json`: title, description, tags, beats, outro question |
| `storyboard` | `story.json`, `notes.md` | `storyboard.json`: one scene per beat |
| `audio` | `storyboard.json` | `audio/001.wav`…, `audio/durations.json` |
| `frames` | `storyboard.json`, `story.json` | `frames/001.png`… |
| `video` | frames, audio | `clips/`, `video.mp4` |

Redoing a step does not redo later ones on its own. After changing the storyboard's text, run
`--from audio`; after changing only headings or numbers, run `--from frames`.

## Writing good notes

The notes are Claude's only source of facts. The prompts tell it never to add numbers, names,
quotes or dates that are not in them, and the code rejects any "quote" that is not word for word
in the notes. So:

- Paste the key facts, figures and real quotes, with who said them.
- Bullet points work well (see `examples/noise-cancelling/notes.md`).
- Without notes, Claude writes an evergreen explainer from general knowledge. Check every fact
  before you publish.

This starter does no web research. For news, collect the facts first, then write the notes.

## The prompts

All prompt text is in [`prompts/`](prompts/) as plain markdown, so you can read, share and tune it
without touching code:

- `system.md`: the role, one line.
- `story.md`: voice, facts, structure (hook → how it works → proof → catch → why it matters →
  debate question) and the JSON shape.
- `storyboard.md`: the director's brief: the six scene kinds, the rules and the JSON shape.

`$words` such as `$topic`, `$notes` and `$beats` are filled in by the code. Every other word is
yours to change. Each answer is checked in `videomaker/writer.py`:

- the storyboard always gets exactly one scene per beat;
- the narration is copied from the story by code, so the director never rewrites it;
- a scene kind whose data is missing falls back to a title card.

## Options

| Flag | Default | Meaning |
|---|---|---|
| `--format short\|wide` | `short` | 1080×1920, 7-10 beats / 1920×1080, 14-22 beats |
| `--engine auto\|cli\|api` | `auto` | Claude Code if installed, else the API |
| `--model` | Claude Code's own / `claude-opus-5-5` | any Claude model id or Claude Code alias |
| `--notes FILE` | none | the facts |
| `--to STEP`, `--from STEP` | all | run part of the pipeline |
| `--project DIR` | | continue or redo an existing project |
| `--out DIR` | `out/` | where new projects go |

| Environment variable | Default | |
|---|---|---|
| `CLAUDE_MODEL` | `claude-opus-5-5` | model for `--engine api` |
| `KOKORO_DIR` | `models/` | folder with the Kokoro model files |
| `KOKORO_VOICE` | `am_michael` | e.g. `af_heart`, `bf_emma` |
| `KOKORO_SPEED` | `1.05` | speaking speed |
| `VIDEO_FONT_BOLD`, `VIDEO_FONT` | Arial / DejaVu | path to a .ttf for headings / body |

Video lengths and beat counts are in `videomaker/formats.py`.

## Voice

The voice is [Kokoro](https://github.com/thewh1teagle/kokoro-onnx), a free text-to-speech model that
runs on your own computer:

```bash
pip install kokoro-onnx
```

Download `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the
[kokoro-onnx releases](https://github.com/thewh1teagle/kokoro-onnx/releases) (the "model files v1.0"
release) into a `models/` folder, or point `KOKORO_DIR` at them. If the files are missing, the
`audio` step says so and makes a silent video instead.

## Changing the look

Everything visual is in `videomaker/frames.py`:

- `PALETTES`: the background and accent colours for each mood;
- `render_scene`: the header, caption and layout;
- one `draw_*` function per scene kind.

For a new scene kind, add a `draw_*` function, register it in `KIND_DRAW`, add it to `KINDS` in
`videomaker/writer.py`, and describe it in `prompts/storyboard.md`.

Shorts keep text out of the areas YouTube covers with its buttons and title (see `safe` in
`formats.py`).

## Layout

```
make_video.py           the command line: runs the steps
prompts/                the prompt text (system, story, storyboard)
videomaker/llm.py       Claude Code CLI or Anthropic API, plus JSON parsing
videomaker/writer.py    steps 1-2, with checks on every answer
videomaker/voice.py     step 3 (Kokoro)
videomaker/frames.py    step 4 (Pillow)
videomaker/stitch.py    step 5 (ffmpeg)
examples/               a finished sample project
```

## Good to know

- Claude Code prints what each call would cost on the API. On a Claude subscription, runs count
  toward your plan's usage and are not billed per run. One Short is about two calls.
- The facts are only as good as your notes. Read the story before you publish.
- Check your platform's rules on AI-generated narration and labelling before uploading.
