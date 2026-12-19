<p align="center"><img src="assets/hero.png" alt="Animated title cards from a 10-line spec. 0 of 144 titles left the frame with auto-fit on, 82 of 144 without. Measured." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-338ced?style=flat-square" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/tests-30_passing-00a888?style=flat-square" alt="30 tests passing">
  <img src="https://img.shields.io/badge/CPU-only-e76624?style=flat-square" alt="CPU only">
</p>

<h1 align="center">🎬 Animated title cards in Korean, Japanese and Latin<br>that never run off the frame.</h1>

<h3 align="center">One small JSON/YAML spec, six named presets, MP4 / GIF / PNG sequence out. With auto-fit on, 0 of 144 test cases overflowed; with it off, 82 did.<br>Measured here: render time, frame timing, overflow. Pillow + numpy, no GPU.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>🛟 82 → 0</h2><b>of 144 titles outside the safe box</b><br><sub>8 texts x 3 frame shapes x 6 presets, auto-fit off → on</sub></td>
<td align="center" width="33%"><h2>⚡ 4 – 17 ms</h2><b>per 1280x720 frame</b><br><sub>tategaki is the cheapest, ink_wipe the dearest</sub></td>
<td align="center" width="33%"><h2>🎯 0 late</h2><b>settle frames, 18 of 18 runs</b><br><sub>at 24, 30 and 60 fps; up to 4 frames early, never after the declared frame</sub></td>
</tr></table>

<p align="center"><a href="#-install">🚀 Install</a> · <a href="#-results">📊 Results</a> · <a href="#%EF%B8%8F-how-it-works">⚙️ How it works</a> · <a href="README.ko.md">🇰🇷 한국어</a></p>

<p align="center"><img src="assets/results.png" alt="Milliseconds per frame for each preset, and declared versus measured frame numbers" width="100%"></p>

<p align="center"><img src="assets/demo.gif" alt="Six title cards: slam-in, stagger, steady shake, ink wipe, vertical tategaki, tracking" width="70%"></p>

## 🌱 New here?

A title card is the screen at the start of a video that shows the name in big text, and usually the text moves in. Making that move by hand in a video editor means setting it up again for every title. This tool lets you write the text and the motion name in a small text file and gets the video back. It is for anyone who makes videos or shorts with Korean, Japanese or English titles.

The big number in the banner, **0 / 144**, means: I tried 144 different titles (short and very long, three screen shapes, six motions) and with the automatic shrinking on, none of them ended up cut off or outside the picture. With it off, 82 of them did. The **8 ms** means one picture of the video takes about a hundredth of a second to draw on an ordinary computer, so a 10-second clip is ready in seconds, not minutes.

## 📖 Words used here

- **Title card**: a screen that shows a title in text, often with a motion.
- **Preset**: a ready-made named motion, such as `slam_in`. You pick the name and do not set the motion yourself.
- **Spec**: the small text file that describes your cards: the words, the size, the preset, how long it lasts.
- **JSON / YAML**: two common ways of writing such a file as plain text. They hold the same information; JSON uses braces and quotes, YAML uses indentation.
- **Frame / fps**: a video is a fast slideshow. Each picture is a frame. fps means frames per second; 30 fps shows 30 pictures every second.
- **ms (millisecond)**: a thousandth of a second. 8 ms is about 1/125 of a second.
- **Safe area / safe box**: an invisible frame inside the picture, 7% in from each edge. Text inside it is not cut off by screens that trim the edges.
- **Auto-fit**: when on, a title that is too wide or too tall is made smaller until it fits the safe area.
- **Easing**: how a motion speeds up and slows down. An "ease-out" starts fast and slows gently to a stop, like a ball rolling to rest.
- **Settle frame**: the frame where the motion has finished and the title stands still.
- **Tategaki**: Japanese vertical writing, top to bottom, with columns starting from the right.
- **Tracking**: the spacing between letters.
- **Squash**: a small shrink when something lands, which makes the hit feel heavy.
- **PNG sequence**: a folder of numbered pictures, one per frame, that a video editor can import. **MP4** is a normal video file; **GIF** is a short looping picture that plays in a web page.
- **CLI**: command-line interface. You use the program by typing a command in a terminal window instead of clicking.
- **ffmpeg**: a free program that packs the pictures into an MP4 or GIF. You need it only for those two formats.
- **Font**: the letter shapes. **SIL Open Font License** means the font may be used and shared freely.
- **Median**: the middle value after sorting; one slow run does not distort it.
- **Ink**: the visible pixels of the text, as opposed to the empty background.

## Before → After

<p align="center"><img src="assets/before-after.png" alt="The same card as plain static text, and one frame from each of the six presets" width="100%"></p>

Left: the card as plain static text (`preset: static`), identical in every frame. Right: the same card with only the preset changed, one real frame per preset taken part-way through its animation. Regenerate with `python analysis/before_after.py`.

## 🤔 Why

Title cards are small: a line or two of text, a background, a motion that fits the mood. Doing them in a video editor means redoing the keyframes for every title, and mixed Korean/Japanese/Latin text tends to overflow or pick the wrong glyph shapes. Here a card is a few lines of data, the motion is a named preset, and the layout is checked.

| Preset | What it does |
|---|---|
| `slam_in` | each line scales down onto the frame, hits, settles with a small squash |
| `stagger` | letters rise into place one after another, each easing out |
| `steady_shake` | fade in, then a smooth decaying shake: two sine waves, no random jumps, no RGB split |
| `ink_wipe` | a soft brush edge with a wobble wipes the text on, left to right |
| `tategaki` | vertical writing, columns right to left; characters drop in top to bottom beside a growing rule |
| `tracking` | wide letter spacing closes up slowly while the title fades in |
| `static` | no motion, for comparisons |

What it leaves out on purpose: per-letter rolling numbers, glitch jitter, giant centred years, random shake. Every preset is a pure function of time, so frame N is the same pixels on every run.

## 🚀 Install

<p align="center"><img src="assets/terminal.gif" alt="pip install, pytest, presets, check and render with real output" width="88%"></p>

```sh
git clone https://github.com/Cray5TP/anime-title-kinetics
cd anime-title-kinetics
pip install -e .
title-kinetics fetch-fonts                       # once: Noto Sans KR + JP (SIL OFL) into ~/.cache/title-kinetics
title-kinetics render examples/minimal.json out.mp4
```

`examples/minimal.json` is the whole spec for one card:

```json
{
  "size": [1280, 720],
  "fps": 30,
  "background": ["#10141b", "#1c2430"],
  "cards": [
    {"preset": "stagger", "duration": 2.8,
     "lines": [{"text": "여름의 끝에서", "size": 0.18, "weight": 800},
               {"text": "At the End of Summer", "size": 0.06}]}
  ]
}
```

Sizes are fractions of the frame height and times are seconds, so a spec works at any resolution. Output type follows the file name: `.mp4` (H.264, needs ffmpeg on PATH), `.gif` (ffmpeg), `.png` (one still, `--at SECONDS`), or a directory for a PNG sequence. YAML specs work with `pip install pyyaml` (`examples/vertical.yaml`).

```python
from title_kinetics import Timeline, load_spec, render

render(load_spec("examples/demo.json"), "demo.mp4")
frame = Timeline(load_spec("examples/minimal.json")).frame(30)   # uint8 RGB array, (720, 1280, 3)
```

Other commands: `title-kinetics presets`, `title-kinetics check spec.json` (lists frames whose text leaves the safe box or touches the canvas edge).

**Fonts.** Nothing is bundled. `fetch-fonts` downloads Noto Sans KR and Noto Sans JP (SIL Open Font License 1.1, from github.com/google/fonts). Hangul and Latin use the KR font, kana and kanji use the JP font, so each script keeps its own glyph shapes. To use another openly licensed font such as Pretendard, download it yourself and set `TITLE_KINETICS_FONT=/path/font.ttf` (or `_KR` / `_JP`). Without any font, Pillow's built-in Latin font is used and CJK shows as boxes.

## 📊 Results

Measured on 2026-12-16: AMD Ryzen 9 7950X3D, Python 3.12.8, numpy 2.4.6, Pillow 13.0.0, Windows 11, CPU only, Noto Sans KR/JP. Raw numbers: [analysis/results.json](analysis/results.json). Reproduce all: `python analysis/bench.py` (about 20 minutes, the overflow sweep is most of it), or one part: `python analysis/bench.py timing`.

| Preset | ms per 1280x720 frame | Settle frame vs declared (24 / 30 / 60 fps) | First visible ink vs declared |
|---|--:|---|---|
| tategaki | 4.3 | 1 to 3 frames early | 0 to 1 frames late |
| stagger | 6.5 | 2 to 3 early | 1 to 2 late |
| slam_in | 7.7 | exact | 0 to 1 late |
| steady_shake | 8.4 | 1 to 2 early | 1 to 2 late |
| tracking | 9.8 | exact | 3 to 8 late |
| ink_wipe | 17.2 | 2 to 4 early | 4 to 11 late |

- **Timing.** Each preset renders one 3.4 s card (102 frames); the table shows the median of 3 passes. The whole 498-frame demo exports in 6.9 s as MP4 (472 KB) and 7.3 s as GIF, 15.7 s as PNG files.
- **Frame accuracy.** Declared settle = the frame the preset's own timing says it finishes. Measured settle = one past the last frame that differs from the held title by more than 2/255 on any channel. The title never settles later than declared (18 of 18). It is early because an ease-out's last frames change by less than that. First visible ink comes later than the declared start for slow ease-ins (`ink_wipe`, `tracking`): at most 11 frames, 200 ms in the worst run.
- **Overflow.** 8 texts (2 to 58 characters of Korean, Japanese and Latin) x 1280x720, 720x1280 and 1080x1080 x 6 presets, sampled every third frame at 15 fps. With auto-fit off and the sizes as written: 82 of 144 settled titles outside the 7% safe box, 77 cases clipped at the canvas edge in some frame. With auto-fit on: 0 and 0.

<table><tr>
<td width="50%"><img src="assets/results.png" alt="Fig. 1 per-preset timing"><br><sub><b>Fig. 1</b> Milliseconds per frame per preset, with declared versus measured frame numbers.</sub></td>
<td width="50%"><img src="assets/before-after.png" alt="Fig. 2 before and after"><br><sub><b>Fig. 2</b> The same card as static text and as one frame per preset.</sub></td>
</tr></table>

### How to read the results

| Number | Good | Worrying |
|---|---|---|
| ms per frame (4 to 17) | Under about 40 ms: a clip renders faster than it plays. | Hundreds of ms per frame: a minute of video would take many minutes. |
| Titles outside the safe box | 0 with auto-fit on, as measured. | Any above 0 means some title would be cut off; the "fit off" 82 shows what happens when you turn the shrinking off. |
| Settle frame vs declared | 0 late: the title is always still by the frame you were told. Early by a few frames is fine, since the last frames of a slowdown are invisible. | Late: the title would still be moving when you expect it to stop. |
| First visible ink vs declared | Small (0 to 2 frames) for fast motions. | Up to 11 frames (200 ms) for `ink_wipe` and `tracking`: not a bug, those start very gently, but remember it if you cut to a beat. |

## ⚙️ How it works

- **Layout first.** Every glyph is rendered once into its own mask (fill and optional stroke). Lines are centred by their real ink, then the whole block shrinks until it fits inside the safe box (`margin`, default 7%). `"fit": false` turns that off.
- **Presets are functions of time.** Each returns offset, scale and alpha per glyph for a time `t`; all end at exactly (0, 0, 1, 1). Compositing uses a sub-pixel affine transform per glyph, so slow motion does not step.
- **Long text speeds up, never overruns.** If a preset needs longer than the card allows (for example `stagger` on 58 characters), the animation plays faster so it settles before the fade-out, keeping a quarter second of hold.
- **Vertical writing.** Characters stack in em-box cells; brackets and the long-vowel mark are turned 90 degrees, `。、` and small kana move to the upper right of their cell. Latin letters stack upright.
- **Export.** MP4 and GIF stream raw frames to ffmpeg (GIF uses a per-clip palette). PNG sequences need no ffmpeg.

## ⚠️ Limits

- **Timings are one machine, one run.** A 16-core desktop; the same preset measured 2 to 3x slower while other programs were running (first pass of this benchmark), so read the table as "a few to a few tens of ms per frame". Single-threaded Pillow, so core count matters little.
- **The accuracy numbers describe the code's own timing**, not a perceptual judgement. Slow ease-ins start visibly later than their declared start by design.
- **Overflow is measured on ink pixels** against a fixed threshold (12/255 from the background); very faint frames (fade start) may not count.
- **Vertical writing is approximate.** No OpenType `vert` glyph substitution (Pillow here has no libraqm); rotation and offsets imitate it. Latin in vertical text stacks upright, words are not turned sideways. Check punctuation-heavy lines by eye.
- **No per-glyph kerning** (Noto uses GPOS kerning, which Pillow's basic layout ignores). Right-to-left and complex scripts are not shaped.
- **`steady_shake` is subtle by design**; in a still frame it looks like the settled title.
- Look values (squash 5%, shake 1.2% of height, brush feather) were tuned by eye on the demo cards only. No footage is involved; backgrounds are flat colours or gradients.

## ⭐ If this helped

A star helps others find it. Preset ideas and numbers from your machine are welcome in an issue.

## 📄 License

MIT, see [LICENSE](LICENSE). Fonts are not bundled; see [CREDITS.md](CREDITS.md).
