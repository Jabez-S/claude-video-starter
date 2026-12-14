"""Steps 1 and 2: the story (narration in beats) and the storyboard (one scene per beat).

Claude writes; this code checks every answer, so a sloppy reply never breaks the later steps:
the storyboard always has one scene per beat, and the narration is copied from the story by code
(the director never rewrites it).
"""
from __future__ import annotations

from . import llm, prompts
from .formats import FORMATS

KINDS = ["title", "stat", "list", "compare", "quote", "outro"]
MOODS = ["curious", "urgent", "hopeful", "serious", "shocked", "calm"]
NO_NOTES = ("(No notes were given. Write an evergreen explainer from well-established knowledge only: "
            "no recent news, no exact figures, names or quotes you are not certain of.)")


def _text(x, limit: int = 300) -> str:
    return " ".join(str(x).split())[:limit] if isinstance(x, (str, int, float)) else ""


def _plain(s: str) -> str:
    """Lower case, straight quotes, single spaces: for comparing a quote with the notes."""
    for a, b in (("‘", "'"), ("’", "'"), ("“", '"'), ("”", '"')):
        s = s.replace(a, b)
    return " ".join(s.lower().split()).strip("\"' ")


# ---- story -------------------------------------------------------------------------------

def write_story(topic: str, notes: str, fmt: str, engine: str = "auto", model: str | None = None) -> dict:
    f = FORMATS[fmt]
    prompt = prompts.fill(
        "story", topic=topic, notes=notes.strip() or NO_NOTES, label=f["label"],
        beats_min=f["beats"][0], beats_max=f["beats"][1], words_min=f["words"][0], words_max=f["words"][1])
    return clean_story(llm.ask_json(prompt, prompts.system(), engine, model))


def clean_story(raw: dict) -> dict:
    beats = []
    for b in raw.get("beats") or []:
        text = _text(b.get("narration") if isinstance(b, dict) else b, 1000)
        if text:
            beats.append({"narration": text})
    if not beats:
        raise ValueError("the story has no beats")
    options = [_text(o, 40) for o in raw.get("outro_options") or [] if _text(o)][:2]
    return {
        "title": _text(raw.get("title"), 100),
        "description": _text(raw.get("description"), 1000),
        "tags": [_text(t, 60) for t in raw.get("tags") or [] if _text(t)][:15],
        "beats": beats,
        "outro_question": _text(raw.get("outro_question"), 120),
        "outro_options": options,
    }


# ---- storyboard --------------------------------------------------------------------------

def make_storyboard(story: dict, notes: str, fmt: str, engine: str = "auto",
                    model: str | None = None) -> dict:
    beats = "\n".join(f"{i}: {b['narration']}" for i, b in enumerate(story["beats"], 1))
    prompt = prompts.fill(
        "storyboard", title=story.get("title") or "", label=FORMATS[fmt]["label"], beats=beats,
        count=len(story["beats"]), notes=notes.strip() or "(none: use only the narration)")
    return clean_board(llm.ask_json(prompt, prompts.system(), engine, model), story, notes)


def clean_board(raw: dict, story: dict, notes: str = "") -> dict:
    """One valid scene per beat, whatever came back. Kinds without their data become titles."""
    by_beat: dict[int, dict] = {}
    for s in raw.get("scenes") or []:
        if isinstance(s, dict):
            try:
                by_beat.setdefault(int(s.get("beat")), s)
            except (TypeError, ValueError):
                continue
    plain_notes = _plain(notes)
    last = len(story["beats"])
    scenes = []
    for i, beat in enumerate(story["beats"], 1):
        s = by_beat.get(i, {})
        kind = s.get("kind") if s.get("kind") in KINDS else "title"
        items = [_text(x, 60) for x in s.get("items") or [] if _text(x)]
        scene = {
            "beat": i,
            "kind": kind,
            "heading": _text(s.get("heading"), 80),
            "subheading": _text(s.get("subheading"), 120),
            "value": _text(s.get("value"), 16),
            "label": _text(s.get("label"), 60),
            "items": items[:4],
            "quote": _text(s.get("quote"), 240),
            "quote_by": _text(s.get("quote_by"), 60),
            "emphasis": [_text(w, 40) for w in s.get("emphasis") or [] if _text(w)][:3],
            "mood": s.get("mood") if s.get("mood") in MOODS else "curious",
            "narration": beat["narration"],      # always the story's words
        }
        if i == last:
            scene["kind"] = "outro"
            scene["heading"] = story.get("outro_question") or scene["heading"]
            scene["items"] = story.get("outro_options") or []
        elif kind == "outro":
            scene["kind"] = "title"
        if scene["kind"] == "stat" and not scene["value"]:
            scene["kind"] = "title"
        if scene["kind"] == "list" and len(items) < 2:
            scene["kind"] = "title"
        if scene["kind"] == "compare":
            if len(items) < 2:
                scene["kind"] = "title"
            scene["items"] = items[:2]
        # A quote must be word for word in the notes; anything else is not a quote.
        if scene["kind"] == "quote" and (not scene["quote"] or _plain(scene["quote"]) not in plain_notes):
            scene["kind"] = "title"
        if not scene["heading"] and scene["kind"] != "outro":
            scene["heading"] = " ".join(beat["narration"].split()[:5])
        scenes.append(scene)
    return {"scenes": scenes}
