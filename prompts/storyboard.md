Video: $title
Format: $label

The narration is finished and will not change. You are the director: decide what is on screen while
each beat is spoken. With the sound off, the pictures alone should tell viewers what this is about.

BEATS (number: narration)
$beats

Facts you may use for numbers, labels and quotes:
---
$notes
---

Return exactly one scene for every beat, in order: $count scenes, each with its "beat" number.
The narration is shown as captions anyway, so never copy it into a heading.

SCENE KINDS
- "title": a big headline for the beat (heading, optional subheading). Use it when nothing below fits.
- "stat": one number that matters. value = the number with digits ("37%", "$4.2B", "180°"),
  label = what it measures, max 6 words.
- "list": 2-4 short items (max 5 words each) for steps, reasons or parts.
- "compare": exactly 2 items, each written "Label: value", for before/after or two sides.
- "quote": ONLY words copied exactly from the facts above, with quote_by = who said them.
  Never turn a paraphrase into a quote.
- "outro": the last scene only. Leave heading empty: it shows the outro question.

RULES
- heading: max 6 words, adds something the narration does not say word for word.
- Numbers, items and quotes come from the narration or the facts. Never invent them.
- Variety: never more than 2 "title" scenes in a row. When a beat has a number, steps or two sides,
  show it as a stat, list or compare.
- emphasis: 1-3 words copied from that beat's narration, highlighted in the captions.
- mood: one of curious, urgent, hopeful, serious, shocked, calm. It sets the scene's colours.

Answer with ONE JSON object and nothing else (no commentary, no code fence), shaped like:
{"scenes": [
  {"beat": 1, "kind": "title", "heading": "...", "subheading": "", "emphasis": ["word"], "mood": "urgent"},
  {"beat": 2, "kind": "stat", "heading": "...", "value": "37%", "label": "what it measures", "emphasis": [], "mood": "serious"},
  {"beat": 3, "kind": "list", "heading": "...", "items": ["...", "..."], "emphasis": [], "mood": "curious"},
  {"beat": 4, "kind": "compare", "heading": "...", "items": ["Before: ...", "After: ..."], "emphasis": [], "mood": "hopeful"},
  {"beat": 5, "kind": "quote", "heading": "...", "quote": "exact words", "quote_by": "who said them", "emphasis": [], "mood": "serious"},
  {"beat": 6, "kind": "outro", "heading": "", "emphasis": [], "mood": "curious"}
]}
