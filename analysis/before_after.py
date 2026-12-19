"""Real frames for the before/after figure: the same card as plain static text, and one frame per preset mid-animation.

Run from the repo root:  python analysis/before_after.py   (writes assets/src/ba_*.jpg)
"""
import pathlib, sys
from PIL import Image

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))
from title_kinetics import Timeline  # noqa: E402

OUT = ROOT / "assets" / "src"
W, H = 960, 540
LINES = [{"text": "夜明けの手紙", "size": 0.2, "weight": 800}, {"text": "A Letter at Dawn · 새벽의 편지", "size": 0.06}]
VERT = [{"text": "星降る町の駅", "size": 0.14}, {"text": "いつかまた会えるまで", "size": 0.06}]
BG = ["#10141b", "#1c2430"]


def card(preset):
    return Timeline({"size": [W, H], "fps": 30, "background": BG, "cards": [{"preset": preset, "duration": 3.4, "lines": VERT if preset == "tategaki" else LINES}]})


Image.fromarray(card("static").frame(45)).save(OUT / "ba_before.jpg", quality=92)
for k, name in enumerate(["slam_in", "stagger", "steady_shake", "ink_wipe", "tategaki", "tracking"]):
    tl = card(name)
    frac = {"slam_in": 0.3, "steady_shake": 0.3, "tracking": 0.25}.get(name, 0.5)
    Image.fromarray(tl.frame(round((0.1 + frac * (tl.settle_time(0) - 0.1)) * 30))).save(OUT / f"ba_after{k}.jpg", quality=92)
print("wrote", len(list(OUT.glob("ba_*.jpg"))), "frames")
