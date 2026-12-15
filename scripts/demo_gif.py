"""Record docs/demo.gif from real clientready output.

Usage: python scripts/demo_gif.py   (needs Pillow: pip install pillow)

Every command really runs, inside a temporary copy of the example project,
and its output is drawn on an animated terminal.
"""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = [
    "clientready init --example",
    "clientready triage",
    'clientready change "Can it also answer on WhatsApp?" --hours 6',
    "clientready accept --quiet",
    "clientready handover",
]
WIDTH, HEIGHT = 1000, 520
PAD, LINE, SIZE = 22, 23, 16
BG, FG, PROMPT, DIM = (22, 24, 30), (228, 230, 236), (120, 208, 140), (140, 146, 160)
RED, AMBER, GREEN = (238, 110, 118), (236, 190, 100), (120, 208, 140)
FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    "C:/Windows/Fonts/consola.ttf",
]


def font() -> ImageFont.ImageFont:
    for path in FONTS:
        if Path(path).exists():
            return ImageFont.truetype(path, SIZE)
    return ImageFont.load_default()


def run(command: str, cwd: Path) -> list[str]:
    args = shlex.split(command)
    args = [sys.executable, "-m", "clientready", *args[1:]]
    env = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8"}
    done = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", env=env)
    lines = (done.stdout + done.stderr).rstrip("\n").splitlines()
    return [line.replace(str(cwd), ".") for line in lines]


def color(line: str):
    low = line.lower()
    if line.startswith("[!!]") or " high " in f" {low[:8]} " or low.startswith("  high"):
        return RED
    if line.startswith("[??]") or low.startswith("  medium"):
        return AMBER
    if line.startswith("[ok]") or "checks passed" in low or low.startswith("verdict: green"):
        return GREEN
    if line.startswith("  "):
        return DIM
    return FG


def frame(lines: list[tuple[str, tuple]], draw_font) -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)
    for i, color_ in enumerate((RED, AMBER, GREEN)):
        draw.ellipse((PAD + i * 20, 12, PAD + 12 + i * 20, 24), fill=color_)
    visible = (HEIGHT - 50) // LINE
    for row, (text, fill) in enumerate(lines[-visible:]):
        draw.text((PAD, 40 + row * LINE), text[:104], font=draw_font, fill=fill)
    return image


def main() -> None:
    draw_font = font()
    frames: list[Image.Image] = []
    durations: list[int] = []
    screen: list[tuple[str, tuple]] = []
    with tempfile.TemporaryDirectory() as tmp:
        cwd = Path(tmp) / "sonrisa-dental"
        cwd.mkdir()
        for command in COMMANDS:
            for n in range(0, len(command) + 1, 5):
                frames.append(frame(screen + [("$ " + command[:n], PROMPT)], draw_font))
                durations.append(45)
            screen.append(("$ " + command, PROMPT))
            output = run(command, cwd)
            if command.endswith("accept --quiet"):
                output = [l for l in output if l.strip()]
            for line in output:
                screen.append((line, color(line)))
                frames.append(frame(screen, draw_font))
                durations.append(70)
            durations[-1] = 1800
            screen.append(("", FG))
    durations[-1] = 4000
    out = ROOT / "docs" / "demo.gif"
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
    print(f"Wrote {out} ({len(frames)} frames, {out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
