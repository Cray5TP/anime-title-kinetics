"""The named presets. Each one is a pure function of time, so frame N always renders the same pixels.

A state function gets a glyph context `g` and the seconds `t` since its line started and returns
(dx, dy, scale, alpha), with dx, dy in pixels. Every preset ends at exactly (0, 0, 1, 1): the settled title.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def smooth(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def out_cubic(u):
    return 1 - (1 - clamp(u)) ** 3


def out_expo(u):
    u = clamp(u)
    return 1.0 if u >= 1 else 1 - 2 ** (-10 * u)


def inout_sine(u):
    return 0.5 - 0.5 * math.cos(math.pi * clamp(u))


@dataclass
class Preset:
    name: str
    doc: str
    state: Callable                        # (g, t, p) -> (dx, dy, scale, alpha)
    anim: Callable                         # (p, n_glyphs) -> seconds one line needs to settle
    defaults: dict = field(default_factory=dict)
    vertical: bool = False
    pivot: str = "glyph"                   # scale around the 'glyph' centre or the whole 'line' centre
    alpha_field: Optional[Callable] = None  # (g, t, p, X, Y) -> per-pixel alpha, for wipes
    rule: Optional[Callable] = None        # (g, t, p) -> 0..1 growth of an accent rule beside a column


def _slam(g, t, p):
    if t <= 0:
        return 0, 0, 1.0, 0.0
    s0 = max(1.0, min(p["from"], 0.98 * g.W / g.line_w))   # never starts wider than the frame
    if t < p["hit"]:
        u = t / p["hit"]
        return 0, 0, s0 + (1 - s0) * u ** 3, min(1.0, u * 3)  # accelerates into the hit
    v = clamp((t - p["hit"]) / p["bounce"])
    return 0, 0, 1 - p["squash"] * math.sin(2 * math.pi * v) * (1 - v), 1.0


def _stagger(g, t, p):
    u = clamp((t - g.gi * p["gap"]) / p["dur"])
    e = out_cubic(u)
    return 0, (1 - e) * p["rise"] * g.size, 0.88 + 0.12 * e, smooth(u * 2.5)


def _shake(g, t, p):
    u = clamp(t / p["shake"])
    env = (1 - u) ** 2                                       # smooth decay, exactly 0 at the end
    amp = p["amp"] * g.H
    return (amp * env * math.sin(2 * math.pi * p["f1"] * t + 0.6),
            amp * env * 0.8 * math.sin(2 * math.pi * p["f2"] * t), 1.0, smooth(t / 0.2))


def _wipe_field(g, t, p, X, Y):
    k = g.size
    feather, wmax = p["feather"] * k, 0.1 * k
    wob = wmax * (0.6 * np.sin(Y / (0.35 * k) + 1.7) + 0.4 * np.sin(Y / (0.13 * k) + 0.4))
    prog = inout_sine(t / p["dur"])
    edge = g.line_x0 - feather - wmax + prog * (g.line_x1 - g.line_x0 + 2 * (feather + wmax)) + wob
    u = np.clip((edge - X) / feather, 0, 1)
    return u * u * (3 - 2 * u)


def _tategaki(g, t, p):
    u = clamp((t - g.gi * p["gap"]) / p["dur"])
    return 0, -(1 - out_cubic(u)) * p["rise"] * g.size, 1.0, smooth(u * 2)


def _tracking(g, t, p):
    u = clamp(t / p["dur"])
    w0 = clamp(0.98 * g.W / g.line_w - 1, 0, p["spread"])    # keep the widest moment inside the frame
    return (g.cx - g.line_cx) * w0 * (1 - out_expo(u)), 0, 1.0, smooth(u * 1.6)


def _rule_growth(g, t, p):
    return out_cubic(t / ((g.n - 1) * p["gap"] + p["dur"]))


PRESETS = {pr.name: pr for pr in [
    Preset("static", "No animation: the plain title, for before/after comparisons.",
           lambda g, t, p: (0, 0, 1.0, 1.0), lambda p, n: 0.0),
    Preset("slam_in", "Each line scales down onto the frame, hits, and settles with a small squash.", _slam,
           lambda p, n: p["hit"] + p["bounce"], {"from": 1.5, "hit": 0.18, "bounce": 0.4, "squash": 0.05}, pivot="line"),
    Preset("stagger", "Letters rise into place one after another, each easing out.", _stagger,
           lambda p, n: (n - 1) * p["gap"] + p["dur"], {"gap": 0.055, "dur": 0.55, "rise": 0.4}),
    Preset("steady_shake", "Fade in, then a smooth decaying hand-held shake: two sine waves, no jumps, no RGB split.", _shake,
           lambda p, n: p["shake"], {"shake": 0.9, "amp": 0.012, "f1": 9.0, "f2": 13.0}),
    Preset("ink_wipe", "A soft brush edge with a wobble wipes the text on from left to right.", lambda g, t, p: (0, 0, 1.0, 1.0),
           lambda p, n: p["dur"], {"dur": 0.95, "feather": 0.4}, alpha_field=_wipe_field),
    Preset("tategaki", "Vertical writing, columns right to left: characters drop in top to bottom beside a growing rule.", _tategaki,
           lambda p, n: (n - 1) * p["gap"] + p["dur"], {"gap": 0.09, "dur": 0.45, "rise": 0.3}, vertical=True, rule=_rule_growth),
    Preset("tracking", "Wide letter spacing closes up slowly while the title fades in.", _tracking,
           lambda p, n: p["dur"], {"dur": 1.5, "spread": 0.5}),
]}


def params_of(card: dict) -> dict:
    return {**PRESETS[card["preset"]].defaults, **card.get("params", {})}
