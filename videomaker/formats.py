"""Video formats: size, length and the screen areas kept free of text."""
from __future__ import annotations

FORMATS = {
    "short": {
        "label": "vertical YouTube Short, 40-55 seconds",
        "size": (1080, 1920),
        "beats": (7, 10),
        "words": (100, 140),
        # YouTube's buttons and title cover the right rail and the bottom of a Short.
        "safe": {"top": 200, "bottom": 430, "left": 90, "right": 110},
    },
    "wide": {
        "label": "16:9 YouTube video, 2-3 minutes",
        "size": (1920, 1080),
        "beats": (14, 22),
        "words": (300, 450),
        "safe": {"top": 90, "bottom": 80, "left": 140, "right": 140},
    },
}

FPS = 30
