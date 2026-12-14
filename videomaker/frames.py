"""Step 4: one PNG per scene, drawn with Pillow.

Every scene = a mood-coloured background, the scene's main element by kind (title, stat, list,
compare, quote, outro) and the narration as a caption with the emphasis words highlighted.
The stitch step adds the motion (a slow zoom) and the voice.
"""
from __future__ import annotations

import os
import random
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .formats import FORMATS

# mood -> (background top, background bottom, accent)
PALETTES = {
    "curious": ((22, 30, 62), (6, 9, 22), (255, 196, 61)),
    "urgent": ((74, 16, 22), (14, 4, 6), (255, 92, 92)),
    "hopeful": ((12, 60, 54), (4, 16, 18), (94, 234, 160)),
    "serious": ((32, 35, 46), (8, 9, 12), (140, 180, 255)),
    "shocked": ((78, 22, 66), (14, 4, 14), (255, 126, 222)),
    "calm": ((16, 46, 80), (5, 12, 24), (130, 210, 255)),
}
TEXT = (246, 245, 240)
DIM = (176, 182, 196)

_FONTS = {
    True: ["arialbd.ttf", "segoeuib.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf",
           "LiberationSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    False: ["arial.ttf", "segoeui.ttf", "Arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
}


@lru_cache(maxsize=256)
def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    own = os.getenv("VIDEO_FONT_BOLD" if bold else "VIDEO_FONT")
    for name in ([own] if own else []) + _FONTS[bold]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


# ---- text layout -------------------------------------------------------------------------

def wrap(draw: ImageDraw.ImageDraw, words: list[str], f, max_w: float) -> list[list[str]]:
    lines, line = [], []
    for w in words:
        if line and draw.textlength(" ".join(line + [w]), font=f) > max_w:
            lines.append(line)
            line = []
        line.append(w)
    if line:
        lines.append(line)
    return lines


def fit(draw, text: str, max_w: float, max_h: float, size: int, bold: bool = True,
        min_size: int = 26, gap: float = 1.18):
    """The largest font (from `size` down) whose wrapped text fits the box."""
    words = text.split()
    while True:
        f = font(size, bold)
        lines = wrap(draw, words, f, max_w)
        line_h = int(size * gap)
        widest = max((draw.textlength(" ".join(l), font=f) for l in lines), default=0)
        if (len(lines) * line_h <= max_h and widest <= max_w) or size <= min_size:
            return f, lines, line_h
        size = max(min_size, int(size * 0.92))


def draw_block(draw, text: str, box: tuple, size: int, fill, bold: bool = True,
               align: str = "center", valign: str = "center", min_size: int = 26) -> int:
    """Wrapped text inside box (x0, y0, x1, y1). Returns the y below the last line."""
    x0, y0, x1, y1 = box
    f, lines, line_h = fit(draw, text, x1 - x0, y1 - y0, size, bold, min_size)
    total = len(lines) * line_h
    y = y0 + (y1 - y0 - total) / 2 if valign == "center" else y0
    for line in lines:
        s = " ".join(line)
        w = draw.textlength(s, font=f)
        x = x0 + (x1 - x0 - w) / 2 if align == "center" else x0
        draw.text((x, y), s, font=f, fill=fill)
        y += line_h
    return int(y)


# ---- one frame ---------------------------------------------------------------------------

def background(size: tuple, top, bottom, accent, seed: int) -> Image.Image:
    w, h = size
    col = Image.new("RGB", (1, 256))
    for y in range(256):
        t = y / 255
        col.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    img = col.resize((w, h), Image.BICUBIC)
    d = ImageDraw.Draw(img, "RGBA")    # RGB image + RGBA drawing = translucent shapes blend in
    rnd = random.Random(seed)
    for _ in range(3):   # a few faint rings, different per scene
        r = rnd.randint(min(w, h) // 4, min(w, h) // 2)
        cx, cy = rnd.randint(0, w), rnd.randint(0, h)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=accent + (28,), width=6)
    return img


def caption(draw, narration: str, emphasis: list[str], box: tuple, size: int, accent) -> None:
    """The narration in a dark panel; emphasis words in the accent colour."""
    x0, y0, x1, y1 = box
    pad = int(size * 0.6)
    f, lines, line_h = fit(draw, narration, x1 - x0 - 2 * pad, y1 - y0 - 2 * pad, size, True, 24, 1.25)
    hi = {w.lower().strip(".,!?;:\"'") for phrase in emphasis for w in phrase.split()}
    panel_h = len(lines) * line_h + 2 * pad
    top = y1 - panel_h
    draw.rounded_rectangle((x0, top, x1, y1), radius=int(size * 0.5), fill=(0, 0, 0, 150))
    y = top + pad
    space = draw.textlength(" ", font=f)
    for line in lines:
        widths = [draw.textlength(w, font=f) for w in line]
        x = x0 + (x1 - x0 - (sum(widths) + space * (len(line) - 1))) / 2
        for word, wd in zip(line, widths):
            colour = accent if word.lower().strip(".,!?;:\"'") in hi else TEXT
            draw.text((x, y), word, font=f, fill=colour)
            x += wd + space
        y += line_h


def card(draw, box: tuple, accent, radius: int = 28) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=(255, 255, 255, 20), outline=accent + (200,), width=4)


def render_scene(scene: dict, story: dict, fmt: str, index: int, total: int) -> Image.Image:
    spec = FORMATS[fmt]
    w, h = spec["size"]
    safe = spec["safe"]
    tall = h > w
    top_c, bottom_c, accent = PALETTES.get(scene.get("mood"), PALETTES["curious"])
    img = background((w, h), top_c, bottom_c, accent, seed=index * 7919 + 13)
    d = ImageDraw.Draw(img, "RGBA")
    L, T, R, B = safe["left"], safe["top"], w - safe["right"], h - safe["bottom"]
    unit = w / 1080 if tall else h / 1080      # scale sizes to the canvas

    # header: accent bar, scene counter, video title
    d.rectangle((L, T, L + int(90 * unit), T + int(10 * unit)), fill=accent)
    small = font(int(30 * unit), True)
    d.text((L, T + int(26 * unit)), f"{index:02d} / {total:02d}", font=small, fill=accent)
    title = story.get("title") or ""
    if title:
        f = font(int(28 * unit), False)
        room = (R - L) * 0.7
        if d.textlength(title, font=f) > room:
            while title and d.textlength(title + "…", font=f) > room:
                title = title[:-1]
            title = title.rstrip() + "…"
        d.text((R - d.textlength(title, font=f), T + int(26 * unit)), title, font=f, fill=DIM)

    # caption at the bottom of the safe area, content in between
    cap_h = int((B - T) * (0.30 if tall else 0.26))
    caption(d, scene["narration"], scene.get("emphasis") or [], (L, B - cap_h, R, B), int(52 * unit), accent)
    box = (L, T + int(100 * unit), R, B - cap_h - int(50 * unit))
    KIND_DRAW.get(scene["kind"], draw_title)(d, scene, box, unit, accent, tall)
    return img


# ---- kinds -------------------------------------------------------------------------------

def draw_title(d, s, box, unit, accent, tall):
    x0, y0, x1, y1 = box
    if s.get("subheading"):
        split = y0 + (y1 - y0) * 0.68
        end = draw_block(d, s["heading"], (x0, y0, x1, split), int(124 * unit), TEXT)
        draw_block(d, s["subheading"], (x0, end + 20 * unit, x1, y1), int(52 * unit), DIM, bold=False, valign="top")
    else:
        draw_block(d, s["heading"], box, int(132 * unit), TEXT)


def draw_stat(d, s, box, unit, accent, tall):
    x0, y0, x1, y1 = box
    hh = (y1 - y0) * 0.22
    draw_block(d, s["heading"], (x0, y0, x1, y0 + hh), int(64 * unit), TEXT)
    mid = y0 + hh + (y1 - y0 - hh) * 0.62
    draw_block(d, s["value"], (x0, y0 + hh, x1, mid), int(300 * unit), accent, min_size=60)
    if s.get("label"):
        draw_block(d, s["label"], (x0, mid + 10 * unit, x1, y1), int(56 * unit), DIM, bold=False, valign="top")


def draw_list(d, s, box, unit, accent, tall):
    x0, y0, x1, y1 = box
    hh = (y1 - y0) * 0.2
    draw_block(d, s["heading"], (x0, y0, x1, y0 + hh), int(72 * unit), TEXT)
    items = s["items"]
    row = (y1 - y0 - hh - 30 * unit) / len(items)
    for i, item in enumerate(items):
        top = y0 + hh + 30 * unit + i * row
        r = min(row * 0.32, 44 * unit)
        cy = top + row / 2
        d.ellipse((x0 + 10 * unit, cy - r, x0 + 10 * unit + 2 * r, cy + r), fill=accent)
        num = font(int(r * 1.1), True)
        n = str(i + 1)
        d.text((x0 + 10 * unit + r - d.textlength(n, font=num) / 2, cy - r * 0.62), n, font=num, fill=(10, 10, 14))
        draw_block(d, item, (x0 + 2 * r + 40 * unit, top, x1, top + row), int(62 * unit), TEXT, align="left")


def draw_compare(d, s, box, unit, accent, tall):
    x0, y0, x1, y1 = box
    hh = (y1 - y0) * 0.2
    draw_block(d, s["heading"], (x0, y0, x1, y0 + hh), int(72 * unit), TEXT)
    gap = 80 * unit
    area = (x0, y0 + hh + 20 * unit, x1, y1)
    for i, item in enumerate(s["items"][:2]):
        label, _, value = item.partition(":")
        if not value:
            label, value = "", label
        if tall:
            ch = (area[3] - area[1] - gap) / 2
            cb = (area[0], area[1] + i * (ch + gap), area[2], area[1] + i * (ch + gap) + ch)
        else:
            cw = (area[2] - area[0] - gap) / 2
            cb = (area[0] + i * (cw + gap), area[1], area[0] + i * (cw + gap) + cw, area[3])
        card(d, cb, accent)
        pad = 30 * unit
        lh = (cb[3] - cb[1]) * 0.3
        if label:
            draw_block(d, label.strip(), (cb[0] + pad, cb[1] + pad, cb[2] - pad, cb[1] + lh), int(46 * unit), DIM, bold=False)
        draw_block(d, value.strip(), (cb[0] + pad, cb[1] + (lh if label else pad), cb[2] - pad, cb[3] - pad),
                   int(110 * unit), accent if i == 1 else TEXT, min_size=34)
    vs = font(int(40 * unit), True)
    if tall:
        my = area[1] + (area[3] - area[1]) / 2
        d.text(((x0 + x1) / 2 - d.textlength("VS", font=vs) / 2, my - 22 * unit), "VS", font=vs, fill=accent)
    else:
        mx = (x0 + x1) / 2
        d.text((mx - d.textlength("VS", font=vs) / 2, (area[1] + area[3]) / 2 - 22 * unit), "VS", font=vs, fill=accent)


def draw_quote(d, s, box, unit, accent, tall):
    x0, y0, x1, y1 = box
    big = font(int(220 * unit), True)
    d.text((x0, y0 - 40 * unit), "“", font=big, fill=accent)
    end = draw_block(d, s["quote"], (x0 + 40 * unit, y0 + 140 * unit, x1 - 20 * unit, y1 - 90 * unit),
                     int(76 * unit), TEXT, align="left")
    if s.get("quote_by"):
        f = font(int(44 * unit), False)
        d.text((x0 + 40 * unit, end + 24 * unit), "— " + s["quote_by"], font=f, fill=DIM)


def draw_outro(d, s, box, unit, accent, tall):
    x0, y0, x1, y1 = box
    split = y0 + (y1 - y0) * (0.6 if s.get("items") else 1.0)
    draw_block(d, s.get("heading") or "", (x0, y0, x1, split), int(110 * unit), TEXT)
    opts = s.get("items") or []
    if len(opts) == 2:
        gap = 90 * unit
        pw = (x1 - x0 - gap) / 2
        ph = min(150 * unit, (y1 - split) * 0.7)
        py = split + (y1 - split - ph) / 2
        for i, opt in enumerate(opts):
            px = x0 + i * (pw + gap)
            d.rounded_rectangle((px, py, px + pw, py + ph), radius=int(ph / 2),
                                fill=accent + (235,) if i == 0 else (255, 255, 255, 30),
                                outline=accent, width=4)
            draw_block(d, opt, (px + 24 * unit, py, px + pw - 24 * unit, py + ph), int(54 * unit),
                       (12, 12, 16) if i == 0 else TEXT, min_size=24)
        orf = font(int(40 * unit), True)
        d.text(((x0 + x1) / 2 - d.textlength("or", font=orf) / 2, py + ph / 2 - 24 * unit), "or", font=orf, fill=DIM)


KIND_DRAW = {"title": draw_title, "stat": draw_stat, "list": draw_list, "compare": draw_compare,
             "quote": draw_quote, "outro": draw_outro}


def make_frames(board: dict, story: dict, fmt: str, folder: Path) -> list[Path]:
    out = folder / "frames"
    out.mkdir(parents=True, exist_ok=True)
    scenes = board["scenes"]
    paths = []
    for i, scene in enumerate(scenes, 1):
        path = out / f"{scene['beat']:03d}.png"
        render_scene(scene, story, fmt, i, len(scenes)).save(path)
        paths.append(path)
    print(f"   {len(paths)} frames in {out}")
    return paths
