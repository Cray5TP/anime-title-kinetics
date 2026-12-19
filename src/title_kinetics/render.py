"""Export: PNG sequence, MP4 (H.264) or GIF. MP4 and GIF pipe raw frames to ffmpeg, which must be on PATH."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from PIL import Image

from .engine import Timeline


def render(spec, out, still: float | None = None) -> Path:
    """spec: path or dict. out: 'x.mp4', 'x.gif', 'x.png' (a single still at `still` seconds) or a directory (PNG sequence)."""
    tl = Timeline(spec)
    out = Path(out)
    ext = out.suffix.lower()
    if ext == ".png":
        Image.fromarray(tl.frame(min(tl.n_frames - 1, round((still or 0) * tl.fps)))).save(out)
        return out
    if ext not in (".mp4", ".gif"):
        out.mkdir(parents=True, exist_ok=True)
        for i in range(tl.n_frames):
            Image.fromarray(tl.frame(i)).save(out / f"frame_{i:05d}.png")
        return out
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg not found on PATH (needed for .mp4/.gif); PNG sequences work without it")
    out.parent.mkdir(parents=True, exist_ok=True)
    codec = (["-vf", "split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle", "-loop", "0"]
             if ext == ".gif" else ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-movflags", "+faststart"])
    p = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{tl.W}x{tl.H}",
                          "-framerate", str(tl.fps), "-i", "-", *codec, str(out)], stdin=subprocess.PIPE)
    for i in range(tl.n_frames):
        p.stdin.write(tl.frame(i).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed")
    return out
