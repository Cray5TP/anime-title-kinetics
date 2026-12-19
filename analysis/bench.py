"""Measures render time per preset, frame-timing accuracy and text-overflow behaviour; writes analysis/results.json.

Run from the repo root:  python analysis/bench.py
"""
import json, math, os, platform, statistics, subprocess, sys, tempfile, time, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))
from title_kinetics import Timeline, load_spec, render, PRESETS  # noqa: E402

LINES = [{"text": "夜明けの手紙", "size": 0.18, "weight": 800}, {"text": "한글 제목 Latin", "size": 0.06}]
ANIM = [n for n in PRESETS if n != "static"]


def card(preset, lines=LINES, dur=3.4, **kw):
    return {"preset": preset, "duration": dur, "lines": lines, **kw}


def timing():
    """Milliseconds per frame for each preset: 1280x720, one 3.4 s card at 30 fps, median of 3 passes."""
    out = {}
    for name in ANIM:
        ln = [{"text": "星降る町の駅", "size": 0.12}, {"text": "いつかまた会えるまで", "size": 0.05}] if name == "tategaki" else LINES
        tl = Timeline(load_spec({"cards": [card(name, ln)]}))
        runs = []
        for _ in range(3):
            t0 = time.perf_counter()
            for i in range(tl.n_frames):
                tl.frame(i)
            runs.append((time.perf_counter() - t0) / tl.n_frames * 1000)
        out[name] = {"ms_per_frame": round(statistics.median(runs), 2), "frames": tl.n_frames}
    return out


def accuracy():
    """Declared vs measured frame numbers, per preset at 24, 30 and 60 fps.

    declared first ink  = ceil(delay * fps)
    declared settle     = ceil(settle_time * fps)
    measured first ink  = first frame differing from the background
    measured settle     = 1 + last frame differing from the held title by more than 2 of 255 on any pixel channel
    """
    rows = []
    for name in ANIM:
        ln = [{"text": "星降る町の駅", "size": 0.12}, {"text": "いつかまた会えるまで", "size": 0.05}] if name == "tategaki" else LINES
        for fps in (24, 30, 60):
            tl = Timeline(load_spec({"fps": fps, "size": [640, 360], "cards": [card(name, ln)]}))
            c = tl.cards[0]
            hold = tl.frame(c.n - 1 - math.ceil(c.card["fade_out"] * fps) - 1).astype(np.int16)
            first, last_diff = None, -1
            for i in range(c.n - math.ceil(c.card["fade_out"] * fps)):
                f = tl.frame(i).astype(np.int16)
                if first is None and np.abs(f - np.asarray(tl.bg).astype(np.int16)).max() > 12:
                    first = i
                if np.abs(f - hold).max() > 2:
                    last_diff = i
            dec_first, dec_settle = math.ceil(c.card["delay"] * fps), math.ceil(tl.settle_time(0) * fps)
            rows.append({"preset": name, "fps": fps, "declared_first_ink": dec_first, "measured_first_ink": first,
                         "declared_settle": dec_settle, "measured_settle": last_diff + 1,
                         "settle_error_frames": last_diff + 1 - dec_settle, "first_error_frames": first - dec_first})
    return rows


SAMPLES = ["夜明け", "夜明けの手紙", "星降る町の小さな駅で待っている", "한글", "여름의 끝에서 만나요", "여름의 끝에서 우리가 함께 걸었던 길",
           "Slow Light", "A Very Long Title That Keeps Going and Going Past the Edge"]
SHAPES = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (1080, 1080)}


def overflow():
    """Every sample x frame shape x preset at 15 fps (every 3rd frame), with fit off (sizes as written) and on.

    rest   = the settled title leaves the safe box (7% margin)
    canvas = any frame has ink touching the canvas edge (clipped)
    """
    res = {}
    for fit in (False, True):
        cases = rest = canvas = 0
        for text in SAMPLES:
            for shape, (w, h) in SHAPES.items():
                for name in ANIM:
                    ln = [{"text": text, "size": 0.12 if name == "tategaki" else 0.16}]
                    tl = Timeline(load_spec({"fps": 15, "size": [w, h], "fit": fit, "cards": [card(name, ln, 2.8)]}))
                    c = tl.cards[0]
                    m = tl.spec["margin"]
                    cases += 1
                    st = math.ceil(tl.settle_time(0) * 15)
                    bad_c = bad_r = False
                    for i in sorted({*range(0, c.n, 3), st}):      # every 3rd frame plus the settled one
                        b = tl.bbox_of_text(i)
                        if b is None:
                            continue
                        if b[0] <= 0 or b[1] <= 0 or b[2] >= w or b[3] >= h:       # ink touching the edge = clipped
                            bad_c = True
                        if i == st and (b[0] < w * m * 0.95 or b[1] < h * m * 0.95 or b[2] > w * (1 - m * 0.95) or b[3] > h * (1 - m * 0.95)):
                            bad_r = True
                    rest += bad_r
                    canvas += bad_c
        res["fit_on" if fit else "fit_off"] = {"cases": cases, "rest_outside_safe_box": rest, "any_frame_outside_canvas": canvas}
    return res


def export_times():
    spec = load_spec(ROOT / "examples" / "demo.json")
    n = Timeline(spec).n_frames
    out = {"demo_frames": n}
    with tempfile.TemporaryDirectory() as d:
        for ext in ("mp4", "gif"):
            t0 = time.perf_counter()
            p = render(spec, pathlib.Path(d) / f"demo.{ext}")
            out[ext] = {"seconds": round(time.perf_counter() - t0, 1), "kb": p.stat().st_size // 1024}
        t0 = time.perf_counter()
        render(spec, pathlib.Path(d) / "seq")
        out["png_sequence"] = {"seconds": round(time.perf_counter() - t0, 1), "files": len(list((pathlib.Path(d) / "seq").iterdir()))}
    return out


def cpu_name():
    try:    # platform.processor() only says "AMD64 Family..." on Windows
        return subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"], capture_output=True, text=True, timeout=30).stdout.strip() or platform.processor()
    except Exception:
        return platform.processor()


if __name__ == "__main__":
    import PIL, numpy
    from title_kinetics.fonts import find_font
    parts = sys.argv[1:] or ["timing", "accuracy", "overflow", "export"]      # e.g. `python analysis/bench.py timing` re-runs one part
    f = ROOT / "analysis" / "results.json"
    res = json.loads(f.read_text(encoding="utf-8")) if f.exists() and sys.argv[1:] else {}
    res["machine"] = {"cpu": cpu_name(), "python": platform.python_version(), "numpy": numpy.__version__, "pillow": PIL.__version__,
                      "os": platform.platform(), "date": time.strftime("%Y-%m-%d"), "font_kr": pathlib.Path(find_font("kr") or "none").name,
                      "font_jp": pathlib.Path(find_font("jp") or "none").name}
    if "timing" in parts:
        res["timing"] = timing(); print("timing", {k: v["ms_per_frame"] for k, v in res["timing"].items()})
    if "accuracy" in parts:
        res["accuracy"] = accuracy()
        errs = [abs(r["settle_error_frames"]) for r in res["accuracy"]]; ferr = [r["first_error_frames"] for r in res["accuracy"]]
        res["accuracy_summary"] = {"rows": len(errs), "settle_max_abs_error_frames": max(errs), "settle_mean_abs_error_frames": round(statistics.mean(errs), 2),
                                   "settle_never_late": all(r["settle_error_frames"] <= 0 for r in res["accuracy"]),
                                   "first_ink_max_error_frames": max(ferr), "first_ink_max_error_ms": round(max(r["first_error_frames"] / r["fps"] for r in res["accuracy"]) * 1000)}
        print("accuracy", res["accuracy_summary"])
    if "overflow" in parts:
        res["overflow"] = overflow(); print("overflow", res["overflow"])
    if "export" in parts:
        res["export"] = export_times(); print("export", res["export"])
    f.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote analysis/results.json")
