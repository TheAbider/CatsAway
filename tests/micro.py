"""The real files on the simulated stick again, this time in MicroPython, the language CircuitPython is built on.

micropython tests/micro.py"""

import random
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0] if "/" in __file__ else ".")
from stick import Stick

MODES = ("STEALTH", "NATURAL", "GHOST", "WIGGLE", "READING", "HUMAN", "OFF")
READY = 4000
random.seed(7)


def run(mode, presses=(), seconds=600, **more):
    s = Stick(random, memory=(MODES.index(mode), 1, 0), **more).press(*presses).plug_in(seconds)
    assert s.boot_error is None and s.error is None, (mode, s.boot_error, s.error)
    assert s.hidden == ["drive", "serial", "midi"] and s.offered == ("mouse",)
    return s


for mode in MODES:
    s = run(mode)
    right, down = sum(r[1] for r in s.reports), sum(r[2] for r in s.reports)
    print(mode, len(s.reports), "reports, ends", (right, down), "pixels from the start")
    assert (len(s.reports) > 0) == (mode != "OFF")
    assert abs(right) <= 140 and abs(down) <= 140

for presses, after in (
    (((READY, 80),), (1, 1, 0)),
    (((READY, 80), (READY + 200, 80)), (6, 1, 0)),
    (((READY, 80), (READY + 200, 80), (READY + 400, 80)), (0, 0, 0)),
    (((READY, 1300),), (0, 1, 0)),
    (((READY, 3400),), (0, 1, 1)),
    (((READY, 6500),), (255, 255, 255)),
):
    s = run("STEALTH", presses, 30, display=True)
    assert tuple(s.memory.values) == after, (presses, s.memory.values)
    assert s.lines[0].text == "CatsAway"

s = Stick(random).press((700, 100)).plug_in(20)
assert s.hidden == [] and s.error is None
assert Stick(random).crash("HARD_FAULT") and not Stick(random).crash("USER")
print("all fine")
