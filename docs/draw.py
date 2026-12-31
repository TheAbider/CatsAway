"""Draws images/quickstart.jpg and images/quickstart-phone.jpg: puts the pointer paths into quickstart.html, then takes a picture of the page,
once wide and once narrow.

python docs/draw.py [path to Chrome]      needs Chrome and Pillow

The paths come from the real movement code, so they change when that changes."""

import re
import subprocess
import sys
import tempfile
from pathlib import Path
from random import Random

DOCS = Path(__file__).resolve().parent
CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
sys.dont_write_bytecode = True
sys.path.insert(0, str(DOCS.parent / "device"))
import config  # noqa: E402
import moves  # noqa: E402

WIDE, HIGH = 380, 176
MARK = "#ff5c5c"  # where a path starts and stops: a color that no mode has
PATHS = {"STEALTH": (40, 5), "NATURAL": (8, 11), "GHOST": (1, 4), "WIGGLE": (1, 2), "READING": (14, 3), "HUMAN": (25, 8)}  # moves, seed


def trail(name, times, seed):
    """Where the pointer goes: one list of points per move."""
    r, away, out = Random(seed), [0, 0], []
    for _ in range(times):
        points = [tuple(away)]
        for right, down, _, _ in moves.MOVES[name](r, away):
            away[0] += right
            away[1] += down
            points.append(tuple(away))
        out.append(points)
    return out


def drawing(name):
    found = trail(name, *PATHS[name])
    flat = [p for move in found for p in move]
    left, right = min(p[0] for p in flat), max(p[0] for p in flat)
    top, bottom = min(p[1] for p in flat), max(p[1] for p in flat)
    zoom = min(6, (WIDE - 40) / max(1, right - left), (HIGH - 40) / max(1, bottom - top))

    def at(p):
        return WIDE / 2 + (p[0] - (left + right) / 2) * zoom, HIGH / 2 + (p[1] - (top + bottom) / 2) * zoom

    rgb = next(m[1] for m in config.MODES if m[0] == name)
    color = "#%02x%02x%02x" % tuple(int(100 + 155 * part / max(rgb)) for part in rgb)
    x0, y0 = at((0, 0))
    grid = "".join(f"M{x0 + n * 10 * zoom:.1f} 0V{HIGH}" for n in range(-60, 61) if 0 < x0 + n * 10 * zoom < WIDE)
    grid += "".join(f"M0 {y0 + n * 10 * zoom:.1f}H{WIDE}" for n in range(-60, 61) if 0 < y0 + n * 10 * zoom < HIGH)
    lines = "".join("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in map(at, move)) for move in found)
    dots = {at(p) for move in found for p in (move if len(flat) < 90 else move[-1:])}
    x1, y1 = at(flat[-1])
    if flat[-1] == (0, 0):
        ends = f'<circle cx="{x0:.1f}" cy="{y0:.1f}" r="9" fill="{MARK}"/>'
    else:
        ends = f'<circle cx="{x0:.1f}" cy="{y0:.1f}" r="7.5" fill="#0f1521" stroke="{MARK}" stroke-width="3"/><circle cx="{x1:.1f}" cy="{y1:.1f}" r="5.5" fill="{MARK}"/>'
    return (
        f'<path d="{grid}" stroke="#1d2636" stroke-width="1.5"/>'
        f'<path d="{lines}" stroke="{color}" stroke-width="2.6" fill="none" stroke-linejoin="round" stroke-linecap="round"/>'
        + "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{color}"/>' for x, y in sorted(dots))
        + ends
    )


def main():
    from PIL import Image

    page = DOCS / "quickstart.html"
    text = page.read_text(encoding="utf-8")
    for name in PATHS:
        text, found = re.subn(rf'(<svg id="{name}"[^>]*>).*?(</svg>)', lambda m, d=drawing(name): m[1] + d + m[2], text, flags=re.S)
        assert found == 1, name
    page.write_text(text, encoding="utf-8", newline="\n")
    sizes = re.findall(r"body \{ width: (\d+)px; height: (\d+)px", text)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        for (wide, high), (name, sharp, quality) in zip(sizes, (("quickstart", 2, 90), ("quickstart-phone", 1.5, 80)), strict=True):
            shot = Path(folder) / f"{name}.png"
            subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={folder}/chrome", f"--force-device-scale-factor={sharp}",
                            f"--window-size={wide},{high}", f"--screenshot={shot}", page.as_uri()], capture_output=True, timeout=60, check=True)
            with Image.open(shot) as picture:
                picture.convert("RGB").save(DOCS / "images" / f"{name}.jpg", quality=quality, optimize=True)


if __name__ == "__main__":
    main()
