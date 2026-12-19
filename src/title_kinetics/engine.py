"""Layout (horizontal and vertical, with auto-fit) and frame composition. Pillow + numpy only."""
from __future__ import annotations

import math
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageChops, ImageDraw

from .fonts import get_font, script_of
from .presets import PRESETS, clamp, params_of, smooth
from .spec import load_spec

ROTATE = set("ー―—～〜…（）()「」『』【】〈〉《》[]")      # turned 90 degrees clockwise in vertical text
SHIFT = {**{c: (0.5, -0.5) for c in "。、，．"}, **{c: (0.13, -0.13) for c in "ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮ"}}
EM_MID = 0.38                                                  # em-box centre sits this far above the baseline


@dataclass
class Glyph:
    ch: str
    fill: Image.Image          # L mask, drawn at (x, y) at rest
    stroke: Image.Image | None
    x: int
    y: int


@dataclass
class Line:
    glyphs: list
    size: int
    color: tuple
    ink: tuple                 # x0, y0, x1, y1 of the settled line


def _glyph(ch, size, weight, sw, vertical):
    """Render one glyph into its own padded canvas. Returns (fill, stroke, adv_px)."""
    f = get_font(script_of(ch), size, weight)
    adv = f.getlength(ch)
    pad = int(size * 0.3) + sw
    if vertical:
        S = int(size * 1.6) + 2 * sw
        if script_of(ch) == "latin":                          # ink-centred; CJK uses the em box
            l, t, r, b = f.getbbox(ch, anchor="ls")
            org = (S / 2 - (l + r) / 2, S / 2 - (t + b) / 2)
        else:
            org = (S / 2 - adv / 2, S / 2 + EM_MID * size)
        size_px = (S, S)
    else:
        org = (pad, int(size * 1.15) + pad)
        size_px = (math.ceil(adv) + 2 * pad, int(size * 1.15) + int(size * 0.45) + 2 * pad)
    masks = []
    for w in ([sw] if sw else []) + [0]:
        m = Image.new("L", size_px, 0)
        ImageDraw.Draw(m).text(org, ch, font=f, fill=255, anchor="ls", stroke_width=w)
        if vertical and ch in ROTATE:
            m = m.rotate(-90)
        masks.append(m)
    return masks[-1], (masks[0] if sw else None), adv


def _union(boxes):
    boxes = [b for b in boxes if b]
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def _ink(g):
    b = g.fill.getbbox()
    return None if b is None else (g.x + b[0], g.y + b[1], g.x + b[2], g.y + b[3])


def _layout_once(card, W, H, k):
    """Lay the card out with every line size multiplied by k."""
    pr = PRESETS[card["preset"]]
    vertical = pr.vertical
    sw_f = card["stroke"]
    lines = []
    for ln in card["lines"]:
        size = max(8, round(ln["size"] * H * k))
        sw = round(size * sw_f)
        gl, pen, items = [], 0.0, []
        for ch in ln["text"]:
            fill, stroke, adv = _glyph(ch, size, ln["weight"], sw, vertical)
            cell = adv + ln["tracking"] * size
            if vertical:
                cell = size * 0.5 if ch == " " else size if script_of(ch) != "latin" else max(0.7 * size, adv * 1.1)
            items.append((ch, fill, stroke, pen, cell))
            pen += cell
        lines.append(SimpleNamespace(size=size, color=ln["color"], items=items, length=pen))
    out = []
    if not vertical:                                        # stack lines, block centred on the frame
        gap = 0.28 * lines[0].size
        top = (H - (sum(L.size for L in lines) + gap * (len(lines) - 1))) / 2
        for L in lines:
            pad = int(L.size * 0.3) + round(L.size * card["stroke"])
            base, x0 = top + L.size * 0.85, (W - L.length) / 2   # 0.85: ascender height as a fraction of size
            glyphs = [Glyph(ch, fill, stroke, round(x0 + pen - pad), round(base - int(L.size * 1.15) - pad))
                      for ch, fill, stroke, pen, _ in L.items]
            out.append(Line(glyphs, L.size, L.color, _union([_ink(g) for g in glyphs])))
            top += L.size + gap
    else:                                                   # columns right to left, main column top-aligned
        colw = [L.size * 1.35 for L in lines]
        block_h = max(L.length for L in lines)
        right, top = (W + sum(colw)) / 2, (H - block_h) / 2
        for i, L in enumerate(lines):
            cx = right - sum(colw[:i]) - colw[i] / 2 - L.size * 0.2   # leave room for the rule on the right
            y0 = top if i == 0 else top + block_h - L.length         # sub columns hang from the bottom
            glyphs = []
            for ch, fill, stroke, pen, cell in L.items:
                dx, dy = SHIFT.get(ch, (0, 0))
                S = fill.size[0]
                glyphs.append(Glyph(ch, fill, stroke, round(cx + dx * L.size - S / 2), round(y0 + pen + cell / 2 + dy * L.size - S / 2)))
            out.append(Line(glyphs, L.size, L.color, _union([_ink(g) for g in glyphs])))
    # centre the block's ink on the frame (advance boxes are not the visible shape)
    x0, y0, x1, y1 = _union([ln.ink for ln in out])
    sx, sy = round(W / 2 - (x0 + x1) / 2) if vertical else 0, round(H / 2 - (y0 + y1) / 2)
    for ln in out:
        for g in ln.glyphs:
            g.x, g.y = g.x + sx, g.y + sy
        b = ln.ink
        ln.ink = (b[0] + sx, b[1] + sy, b[2] + sx, b[3] + sy)
    return out


def layout_card(card, W, H, margin, fit=True):
    """Returns (lines, fit_factor). With fit on, the whole block shrinks until its ink is inside the safe box."""
    sw_, sh_ = W * (1 - 2 * margin), H * (1 - 2 * margin)
    k = 1.0
    for _ in range(4):
        lines = _layout_once(card, W, H, k)
        x0, y0, x1, y1 = _union([ln.ink for ln in lines])
        f = min(1.0, sw_ / (x1 - x0), sh_ / (y1 - y0))
        if not fit or f >= 0.999:
            break
        k *= f * 0.995
    return lines, k


def _bg(spec):
    W, H = spec["size"]
    cols = spec["background"]
    if len(cols) == 1:
        return Image.new("RGB", (W, H), cols[0])
    t = np.linspace(0, 1, H)[:, None, None]
    a, b = np.array(cols[0]), np.array(cols[1])
    return Image.fromarray(np.broadcast_to((a + (b - a) * t).round().astype(np.uint8), (H, W, 3)).copy())


def _blit(dst, color, mask, tl, s, alpha):
    """Paste `color` through `mask` scaled by s with its top-left at float position tl (sub-pixel)."""
    w, h = mask.size
    ix, iy = math.floor(tl[0]), math.floor(tl[1])
    fx, fy = tl[0] - ix, tl[1] - iy
    ow, oh = math.ceil(w * s) + 2, math.ceil(h * s) + 2
    if s == 1.0 and fx == 0 and fy == 0:
        m = mask
    else:
        m = mask.transform((ow, oh), Image.AFFINE, (1 / s, 0, -fx / s, 0, 1 / s, -fy / s), Image.BICUBIC)
    if alpha < 0.999:
        m = m.point([round(i * alpha) for i in range(256)])
    dst.paste(color, (ix, iy), m)


class Timeline:
    """A spec turned into frames: Timeline(spec).frame(i) -> uint8 RGB array (H, W, 3)."""

    def __init__(self, spec):
        self.spec = spec if spec.get("_norm") else load_spec(spec)
        sp = self.spec
        self.W, self.H = sp["size"]
        self.fps = sp["fps"]
        self.bg = _bg(sp)
        self.cards, t0 = [], 0
        for c in sp["cards"]:
            n = round(c["duration"] * self.fps)
            lines, k = layout_card(c, self.W, self.H, sp["margin"], sp["fit"])
            cs = SimpleNamespace(card=c, lines=lines, fit=k, f0=t0, n=n, p=params_of(c), pr=PRESETS[c["preset"]], speed=1.0)
            anim = max(cs.pr.anim(cs.p, len(ln.glyphs)) for ln in lines) + (len(lines) - 1) * c["line_delay"]
            room = max(0.05, c["duration"] - c["fade_out"] - 0.25 - c["delay"])   # keep a quarter second of hold
            cs.speed = max(1.0, anim / room)                  # long text: play the animation faster, never overrun the card
            self.cards.append(cs)
            t0 += n
        self.n_frames = t0

    def locate(self, i):
        for c in self.cards:
            if i < c.f0 + c.n:
                return c, (i - c.f0) / self.fps
        raise IndexError(i)

    def settle_time(self, ci):
        """Seconds from card start until the last letter has settled (declared by the preset)."""
        c = self.cards[ci]
        anim = max(c.pr.anim(c.p, len(ln.glyphs)) for ln in c.lines) + (len(c.lines) - 1) * c.card["line_delay"]
        return c.card["delay"] + anim / c.speed

    def frame(self, i):
        c, t = self.locate(i)
        card, pr, p = c.card, c.pr, c.p
        img = self.bg.copy()
        fo = card["fade_out"]
        fade = 1.0 - smooth((t - (card["duration"] - fo)) / fo) if fo else 1.0
        for li, ln in enumerate(c.lines):
            tl = (t - card["delay"]) * c.speed - li * card["line_delay"]
            x0, y0, x1, y1 = ln.ink
            lcx, lcy = (x0 + x1) / 2, (y0 + y1) / 2
            n = len(ln.glyphs)
            if pr.rule and tl > 0:
                grow = pr.rule(SimpleNamespace(n=n), tl, p)
                rx = x1 + ln.size * 0.28
                bar = Image.new("L", (max(2, round(ln.size * 0.05)), max(1, round((y1 - y0) * grow))), round(230 * fade))
                img.paste(card["accent"], (round(rx), y0), bar)
            for gi, g in enumerate(ln.glyphs):
                gx, gy = g.fill.size
                cx, cy = g.x + gx / 2, g.y + gy / 2
                ctx = SimpleNamespace(li=li, gi=gi, n=n, size=ln.size, W=self.W, H=self.H, line_w=x1 - x0, line_x0=x0,
                                      line_x1=x1, line_cx=lcx, cx=cx)
                dx, dy, s, a = pr.state(ctx, tl, p)
                a *= fade
                if a <= 0.002:
                    continue
                if pr.pivot == "line":                      # scale the whole line about its centre
                    cx, cy = lcx + (cx - lcx) * s + dx, lcy + (cy - lcy) * s + dy
                else:
                    cx, cy = cx + dx, cy + dy
                tl_xy = (cx - gx * s / 2, cy - gy * s / 2)
                for mask, color in ((g.stroke, card["stroke_color"]), (g.fill, ln.color)):
                    if mask is None:
                        continue
                    if pr.alpha_field:                      # per-pixel alpha, e.g. the wipe edge
                        X, Y = np.meshgrid(np.arange(gx) + g.x + 0.5, np.arange(gy) + g.y + 0.5)
                        fld = Image.fromarray((pr.alpha_field(ctx, tl, p, X, Y) * 255).astype(np.uint8))
                        mask = ImageChops.multiply(mask, fld)
                    _blit(img, color, mask, tl_xy, s, a)
        return np.asarray(img)

    def bbox_of_text(self, i):
        """Ink box of everything differing from the plain background in frame i, or None."""
        diff = np.abs(self.frame(i).astype(np.int16) - np.asarray(self.bg).astype(np.int16)).max(axis=2) > 12
        ys, xs = np.where(diff)
        return None if len(xs) == 0 else (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
