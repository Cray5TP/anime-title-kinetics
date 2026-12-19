"""Renders the README demo GIF from examples/demo.json (smaller and slower-fps than the spec so the file stays small).

Run from the repo root:  python analysis/make_demo.py
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))
from title_kinetics import render  # noqa: E402

spec = json.loads((ROOT / "examples" / "demo.json").read_text(encoding="utf-8"))
spec.update(size=[640, 360], fps=20)
out = render(spec, ROOT / "assets" / "demo.gif")
print("wrote", out, out.stat().st_size // 1024, "KB")
