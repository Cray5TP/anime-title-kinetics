"""Spec loading and validation. JSON always; YAML if PyYAML is installed.

Sizes are fractions of the frame height, times are seconds, so one spec works at any resolution.
"""
from __future__ import annotations

import json
from pathlib import Path

from .presets import PRESETS

DEFAULT = {"size": [1280, 720], "fps": 30, "background": "#0f1216", "margin": 0.07, "fit": True}
CARD = {"preset": "slam_in", "duration": 2.8, "delay": 0.1, "fade_out": 0.3, "line_delay": 0.18, "color": "#f4f1ea",
        "stroke": 0.0, "stroke_color": "#0f1216", "accent": "#e8573a"}
LINE = {"size": None, "weight": 700, "color": None, "tracking": 0.0}


class SpecError(ValueError):
    pass


def _hex(v, where):
    if not (isinstance(v, str) and len(v) == 7 and v[0] == "#"):
        raise SpecError(f"{where}: expected '#rrggbb', got {v!r}")
    return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))


def load_spec(src) -> dict:
    """src: path to .json/.yaml/.yml, or an already parsed dict."""
    if isinstance(src, (str, Path)):
        p = Path(src)
        text = p.read_text(encoding="utf-8")
        if p.suffix.lower() in (".yaml", ".yml"):
            import yaml
            src = yaml.safe_load(text)
        else:
            src = json.loads(text)
    return normalize(src)


def normalize(raw: dict) -> dict:
    if not isinstance(raw, dict) or not raw.get("cards"):
        raise SpecError("spec needs a non-empty 'cards' list")
    spec = {**DEFAULT, **{k: v for k, v in raw.items() if k != "cards"}}
    w, h = spec["size"]
    if not (isinstance(w, int) and isinstance(h, int) and w >= 64 and h >= 64 and w % 2 == 0 and h % 2 == 0):
        raise SpecError("size must be two even integers >= 64")
    if not 1 <= spec["fps"] <= 120:
        raise SpecError("fps must be 1..120")
    bg = spec["background"]
    spec["background"] = [_hex(c, "background") for c in (bg if isinstance(bg, list) else [bg])][:2]
    cards = []
    for n, c in enumerate(raw["cards"]):
        where = f"cards[{n}]"
        c = {**CARD, **c}
        if c["preset"] not in PRESETS:
            raise SpecError(f"{where}: unknown preset {c['preset']!r}; choose from {', '.join(PRESETS)}")
        lines = c.pop("lines", None) or ([c.pop("text")] if "text" in c else [])
        if not lines:
            raise SpecError(f"{where}: needs 'text' or 'lines'")
        c["lines"] = []
        for k, ln in enumerate(lines):
            ln = {"text": ln} if isinstance(ln, str) else dict(ln)
            if not str(ln.get("text", "")).strip():
                raise SpecError(f"{where}.lines[{k}]: empty text")
            ln = {**LINE, **ln}
            ln["size"] = ln["size"] or (0.16 if k == 0 else 0.06)
            ln["color"] = _hex(ln["color"] or c["color"], where)
            c["lines"].append(ln)
        for key in ("color", "stroke_color", "accent"):
            c[key] = _hex(c[key], f"{where}.{key}")
        if c["duration"] <= c["delay"] + c["fade_out"]:
            raise SpecError(f"{where}: duration must exceed delay + fade_out")
        cards.append(c)
    spec["cards"] = cards
    spec["_norm"] = True
    return spec
