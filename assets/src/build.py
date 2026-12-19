"""Copies analysis/results.json into data.js for the HTML pages: python assets/src/build.py"""
import json, pathlib
HERE = pathlib.Path(__file__).parent
data = json.loads((HERE.parent.parent / "analysis" / "results.json").read_text())
(HERE / "data.js").write_text("const DATA = " + json.dumps(data) + ";\n")
print("wrote data.js")
