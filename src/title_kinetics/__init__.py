"""Animated title cards (Korean, Japanese, Latin) from a small JSON/YAML spec. CPU only."""
from .engine import Timeline
from .fonts import fetch_fonts
from .presets import PRESETS
from .render import render
from .spec import SpecError, load_spec

__version__ = "0.1.0"
__all__ = ["Timeline", "PRESETS", "render", "load_spec", "SpecError", "fetch_fonts"]
