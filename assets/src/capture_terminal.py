"""Runs the real commands and stores their real output for terminal.html (terminal_data.js).
Run from the repo root:  python assets/src/capture_terminal.py
(out/install.txt holds the last line of a real `pip install -e .` in a fresh venv, if present.)"""
import json, os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).parent.parent.parent
lines = []
install = ROOT / "out" / "install.txt"
if install.exists():
    lines += [["cmd", "pip install -e ."], ["out", install.read_text().strip()]]
for cmd in ("python -m pytest -q -p no:cacheprovider", "python -m title_kinetics presets", "python -m title_kinetics check examples/demo.json",
            "python -m title_kinetics render examples/demo.json out/demo.mp4"):
    r = subprocess.run([sys.executable, *cmd.split()[1:]], cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"})
    lines += [["cmd", cmd], ["out", (r.stdout.strip() or r.stderr.strip()).replace("\\", "/")]]
(pathlib.Path(__file__).parent / "terminal_data.js").write_text("const LINES = " + json.dumps(lines) + ";\n")
print("wrote terminal_data.js")
