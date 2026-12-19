"""Command line: render, check, presets, fetch-fonts."""
from __future__ import annotations

import argparse
import sys

from .engine import Timeline
from .fonts import fetch_fonts
from .presets import PRESETS
from .render import render
from .spec import SpecError, load_spec


def check(spec) -> int:
    """Report any frame whose ink leaves the safe box (rest) or the canvas (any frame)."""
    tl = Timeline(spec)
    m = tl.spec["margin"]
    safe = (tl.W * m * 0.95, tl.H * m * 0.95, tl.W * (1 - m * 0.95), tl.H * (1 - m * 0.95))
    bad = 0
    for ci, c in enumerate(tl.cards):
        for i in range(c.f0, c.f0 + c.n):
            b = tl.bbox_of_text(i)
            if b is None:
                continue
            at_rest = i / tl.fps - c.f0 / tl.fps >= tl.settle_time(ci)
            clipped = b[0] <= 0 or b[1] <= 0 or b[2] >= tl.W or b[3] >= tl.H     # ink touching the canvas edge
            if (at_rest and (b[0] < safe[0] or b[1] < safe[1] or b[2] > safe[2] or b[3] > safe[3])) or (not at_rest and clipped):
                bad += 1
                print(f"card {ci} frame {i}: ink {b} outside {'safe box' if at_rest else 'canvas'}")
    print(f"{tl.n_frames} frames checked, {bad} outside")
    return 1 if bad else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="title-kinetics", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render", help="render a spec to .mp4, .gif, a .png still, or a directory of PNGs")
    r.add_argument("spec")
    r.add_argument("out")
    r.add_argument("--at", type=float, help="seconds into the spec for a .png still")
    c = sub.add_parser("check", help="find frames whose text leaves the safe box or the canvas")
    c.add_argument("spec")
    sub.add_parser("presets", help="list presets")
    sub.add_parser("fetch-fonts", help="download Noto Sans KR and JP (SIL OFL) into the cache")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "presets":
            for p in PRESETS.values():
                print(f"{p.name:14s} {p.doc}")
        elif a.cmd == "fetch-fonts":
            for p in fetch_fonts():
                print("ready", p)
        elif a.cmd == "check":
            return check(load_spec(a.spec))
        else:
            print("wrote", render(load_spec(a.spec), a.out, a.at))
    except (SpecError, RuntimeError, OSError) as e:
        print("error:", e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
