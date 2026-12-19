"""Font lookup. Nothing is bundled. Order: env override, cached Noto Sans KR/JP (SIL OFL 1.1), system fonts, Pillow's default.

Hangul and Latin come from the KR font, kana and kanji from the JP font, so each script uses its own glyph shapes.
"""
from __future__ import annotations

import os
import urllib.request
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

CACHE = Path(os.environ.get("TITLE_KINETICS_CACHE", Path.home() / ".cache" / "title-kinetics"))
BASE = "https://github.com/google/fonts/raw/main/ofl/"
FONTS = {"NotoSansKR.ttf": BASE + "notosanskr/NotoSansKR%5Bwght%5D.ttf",
         "NotoSansJP.ttf": BASE + "notosansjp/NotoSansJP%5Bwght%5D.ttf"}
SYSTEM = {"kr": ["C:/Windows/Fonts/malgun.ttf", "/usr/share/fonts/truetype/noto/NotoSansKR-Regular.ttf",
                 "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/System/Library/Fonts/AppleSDGothicNeo.ttc",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arial.ttf"],
          "jp": ["C:/Windows/Fonts/YuGothB.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
                 "/System/Library/Fonts/Hiragino Sans GB.ttc"]}


def fetch_fonts() -> list[Path]:
    """Download Noto Sans KR and JP into the cache (two requests, once). Returns the file paths."""
    CACHE.mkdir(parents=True, exist_ok=True)
    out = []
    for name, url in FONTS.items():
        dest = CACHE / name
        if not dest.exists():
            req = urllib.request.Request(url, headers={"User-Agent": "title-kinetics"})
            dest.write_bytes(urllib.request.urlopen(req, timeout=120).read())
        out.append(dest)
    return out


def script_of(ch: str) -> str:
    """'kr' (Hangul), 'jp' (kana, kanji, CJK punctuation) or 'latin'."""
    o = ord(ch)
    if 0xAC00 <= o <= 0xD7A3 or 0x1100 <= o <= 0x11FF or 0x3130 <= o <= 0x318F:
        return "kr"
    if 0x3000 <= o <= 0x30FF or 0x31F0 <= o <= 0x31FF or 0x3400 <= o <= 0x9FFF or 0xFF00 <= o <= 0xFFEF:
        return "jp"
    return "latin"


def find_font(script: str) -> str | None:
    key = "jp" if script == "jp" else "kr"
    names = ("NotoSansJP.ttf", "NotoSansKR.ttf") if key == "jp" else ("NotoSansKR.ttf", "NotoSansJP.ttf")
    cands = [os.environ.get(f"TITLE_KINETICS_FONT_{key.upper()}"), os.environ.get("TITLE_KINETICS_FONT"),
             *[CACHE / n for n in names], *SYSTEM[key], *SYSTEM["kr"]]
    for p in cands:
        if p and Path(p).exists():
            return str(p)
    return None


@lru_cache(maxsize=128)
def get_font(script: str, size: int, weight: int = 700) -> ImageFont.FreeTypeFont:
    path = find_font(script)
    if path is None:
        return ImageFont.load_default(size)             # Latin only, but always works offline
    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_axes([weight])               # wght axis of the variable Noto fonts
    except (OSError, AttributeError):
        pass                                            # static font: no weight axis
    return f
