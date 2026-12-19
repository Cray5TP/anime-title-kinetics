import math
import shutil

import numpy as np
import pytest

from title_kinetics import PRESETS, SpecError, Timeline, load_spec, render
from title_kinetics.cli import main
from title_kinetics.fonts import find_font, script_of

HAVE_FONT = find_font("kr") is not None and "Noto" in find_font("kr")
needs_font = pytest.mark.skipif(not HAVE_FONT, reason="run `title-kinetics fetch-fonts` for the CJK tests")


def spec(preset="stagger", text="Dawn Letter", fps=30, size=(480, 270), **kw):
    return load_spec({"fps": fps, "size": list(size), "cards": [{"preset": preset, "duration": 2.4, "lines": [text], **kw}]})


def test_script_of():
    assert [script_of(c) for c in "A한ひ夜。"] == ["latin", "kr", "jp", "jp", "jp"]


@pytest.mark.parametrize("bad", [{}, {"cards": []}, {"cards": [{"text": "x", "preset": "nope"}]}, {"cards": [{"preset": "slam_in"}]},
                                 {"size": [101, 64], "cards": [{"text": "x"}]}, {"cards": [{"text": "x", "color": "red"}]},
                                 {"cards": [{"text": "x", "duration": 0.2}]}])
def test_bad_specs_raise(bad):
    with pytest.raises(SpecError):
        load_spec(bad)


def test_yaml_and_json_agree(tmp_path):
    yaml = pytest.importorskip("yaml")
    raw = {"size": [320, 180], "cards": [{"text": "Dawn", "preset": "tracking"}]}
    (tmp_path / "a.json").write_text(__import__("json").dumps(raw))
    (tmp_path / "a.yaml").write_text(yaml.safe_dump(raw))
    assert load_spec(tmp_path / "a.json") == load_spec(tmp_path / "a.yaml")


@pytest.mark.parametrize("name", [n for n in PRESETS if n != "static"])
def test_deterministic_and_settles_on_declared_frame(name):
    tl = Timeline(spec(name))
    assert np.array_equal(tl.frame(20), Timeline(spec(name)).frame(20))      # same pixels every run
    settle = math.ceil(tl.settle_time(0) * tl.fps)
    c = tl.cards[0]
    hold = tl.frame(c.n - 12).astype(int)                                     # before the fade-out
    assert np.abs(tl.frame(settle + 1).astype(int) - hold).max() <= 2        # settled on the declared frame
    assert np.abs(tl.frame(max(0, settle - 8)).astype(int) - hold).max() > 2  # and not long before it


@pytest.mark.parametrize("name", [n for n in PRESETS if n != "static"])
def test_starts_empty_and_ends_empty(name):
    tl = Timeline(spec(name))
    assert tl.bbox_of_text(0) is None
    assert tl.bbox_of_text(tl.n_frames - 1) is None or name == "static"       # fade-out reaches background


def test_fit_keeps_long_text_inside_safe_box():
    long = "A Very Long Title That Keeps Going and Going Past the Edge"
    for fit in (False, True):
        tl = Timeline(load_spec({"size": [480, 270], "fit": fit, "cards": [{"preset": "static", "lines": [{"text": long, "size": 0.2}]}]}))
        x0, _, x1, _ = tl.bbox_of_text(40)
        assert (x0 >= 480 * 0.07 * 0.95 and x1 <= 480 * 0.93 * 1.05) == fit


def test_slam_never_wider_than_frame():
    tl = Timeline(spec("slam_in", "Wide Title Here", size=(480, 270)))
    for i in range(0, tl.n_frames, 2):
        b = tl.bbox_of_text(i)
        assert b is None or (b[0] > 0 and b[2] < 480)     # ink never touches the edge


def test_shake_has_no_jumps():
    tl = Timeline(spec("steady_shake", "Dawn"))
    xs = [tl.bbox_of_text(i)[0] for i in range(9, 30)]
    assert max(abs(a - b) for a, b in zip(xs, xs[1:])) <= 4                   # a few px per frame, never a jump


@needs_font
def test_tategaki_stacks_top_to_bottom_and_turns_long_vowel():
    tl = Timeline(spec("tategaki", "ラーメン", size=(360, 640)))
    lay = tl.cards[0].lines[0]
    ys = [g.y for g in lay.glyphs]
    assert ys == sorted(ys) and len(set(g.x for g in lay.glyphs)) == 1
    bar = lay.glyphs[1].fill.getbbox()                                         # 'ー' turned: taller than wide
    assert bar[3] - bar[1] > bar[2] - bar[0]


@needs_font
def test_trilingual_card_renders():
    tl = Timeline(spec("stagger", "夜明け 여름 Dawn"))
    assert tl.bbox_of_text(60) is not None


def test_render_png_sequence_and_still(tmp_path):
    s = spec("slam_in")
    render(s, tmp_path / "seq")
    assert len(list((tmp_path / "seq").glob("frame_*.png"))) == Timeline(s).n_frames
    assert render(s, tmp_path / "one.png", still=0.6).exists()


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
@pytest.mark.parametrize("ext", ["mp4", "gif"])
def test_render_video(tmp_path, ext):
    assert render(spec("tracking"), tmp_path / f"o.{ext}").stat().st_size > 1000


def test_cli(tmp_path, capsys):
    (tmp_path / "s.json").write_text('{"size":[320,180],"cards":[{"text":"Dawn","preset":"stagger"}]}')
    assert main(["check", str(tmp_path / "s.json")]) == 0
    assert main(["render", str(tmp_path / "s.json"), str(tmp_path / "o.png"), "--at", "1"]) == 0
    assert main(["render", str(tmp_path / "missing.json"), str(tmp_path / "o.png")]) == 2
    assert main(["presets"]) == 0
    assert "tategaki" in capsys.readouterr().out
