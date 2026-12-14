Topic: $topic

Notes (your only source of facts):
---
$notes
---

Write the narration for ONE $label about this topic.

VOICE
- Write for the ear: short sentences, active voice, concrete nouns, one idea per sentence.
- A text-to-speech voice reads this and only understands punctuation. Vary sentence length: a long
  sentence, then a short punch. Ask real questions with "?". No chains of commas or bracketed asides.
- Write numbers with digits ("$4.2B", "37%", "2025"). The voice says them; captions show them.
- Never write "in this video", "let's dive in", "like and subscribe", emojis or stage directions.

FACTS
- Use ONLY facts from the notes. Never invent numbers, quotes, dates, names or motives.
- If the notes are thin, say less, not more. Dramatize with structure and rhythm, never with made-up detail.

STRUCTURE
- $words_min-$words_max words in total, split into $beats_min-$beats_max beats.
  One beat = one picture on screen: start a new beat whenever the picture should change.
- Beat 1 is the hook: tension, stakes or surprise in 8-14 words. Never a date, an outlet or a summary.
- Then, in order: what happened or how it works; who did it and where; the proof or the number that
  matters; the catch; why it matters to the viewer.
- Each beat ends so the next one feels necessary.
- The LAST beat is the outro: one lead-in sentence, then ONE sharp question that splits viewers into
  two fair sides (not "what do you think?"). End on the question.

ALSO WRITE
- title: YouTube title, max 90 characters, specific and honest (no clickbait the video cannot back up).
- description: 2-3 sentences.
- tags: 8-12 search phrases.
- outro_question: the outro question for the screen, max 12 words, ends with "?".
- outro_options: the two sides, 2-4 words each.

Answer with ONE JSON object and nothing else (no commentary, no code fence), shaped like:
{
  "title": "...",
  "description": "...",
  "tags": ["..."],
  "beats": [{"narration": "spoken words of beat 1"}, {"narration": "spoken words of beat 2"}],
  "outro_question": "...?",
  "outro_options": ["Side A", "Side B"]
}
