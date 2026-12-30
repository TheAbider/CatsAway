"""Breaks the program on purpose, one line at a time, and checks that the tests notice every time.

python tests/breaks.py [-j how many at once] [words to pick some of them]"""

import argparse
import concurrent.futures
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BREAKS = [
    # boot.py
    ("boot.py", "    storage.disable_usb_drive()\n", ""),
    ("boot.py", "    usb_cdc.disable()\n", ""),
    ("boot.py", "        usb_midi.disable()\n", "        pass\n"),
    ("boot.py", "    usb_hid.enable((usb_hid.Device.MOUSE,))\n", ""),
    ("boot.py", "product=product", "product=maker"),
    ("boot.py", "        if not button.value:", "        if button.value:"),
    ("boot.py", "if pressed(config.EDIT_WINDOW):", "if not button.value:"),  # version 2's way in
    ("boot.py", "maker, product, vendor_id, product_id = config.IDENTITY\n", ""),
    ("boot.py", "    show(0, 40, 0)\n", ""),
    ("boot.py", "show(20, 20, 20)\n", ""),
    ("boot.py", "    power.switch_to_output(True)", "    power.switch_to_output(False)"),
    # code.py
    ("code.py", "return time.monotonic_ns() // 1000000", "return int(time.monotonic() * 1000)"),
    ("code.py", "if usb_cdc.console is None:", "if usb_cdc.console is not None:"),
    ("code.py", "reload_on_error=True", "reload_on_error=False"),
    ("code.py", "bytes((green, red, blue))", "bytes((red, green, blue))"),
    ("code.py", "cat.step(not button.value, supervisor.runtime.usb_connected, now)", "cat.step(not button.value, True, now)"),
    ("code.py", "started = clock()\n", "started = clock()\nrandom.seed(1)\n"),
    ("code.py", "        display.update(cat, started, now)", "        pass"),
    ("code.py", "    power.switch_to_output(True)", "    power.switch_to_output(False)"),
    # safemode.py
    ("safemode.py", "!= supervisor", "== supervisor"),
    ("safemode.py", "    time.sleep(1)\n", ""),
    ("safemode.py", "    microcontroller.reset()\n", ""),
    # button.py
    ("button.py", "    STEADY = 15", "    STEADY = 0"),
    ("button.py", "    STEADY = 15", "    STEADY = 60"),
    ("button.py", "                    self._taps = 0\n", ""),
    ("button.py", "(now if contact else self._changed_at)", "now"),
    ("button.py", "self._taps and not contact and now", "self._taps and now"),
    ("button.py", "if held >= ms)", "if held > ms + 60)"),
    ("button.py", "hold, self.hold = self.hold, 0", "hold = self.hold"),
    # moves.py
    ("moves.py", "* 1.4142 * spread", "* spread"),
    ("moves.py", "    return -step if abs(away) > LEASH and step * away > 0 else step", "    return step"),
    ("moves.py", "step * away > 0 else step", "step * away < 0 else step"),
    ("moves.py", "            x, y = -right, -down\n", "            x, y = 0, 0\n"),
    ("moves.py", "    far = 1 + r.random() * 2", "    far = 4 + r.random() * 2"),
    ("moves.py", "    steps = r.randint(4, 16)", "    steps = r.randint(4, 8)"),
    ("moves.py", "right = int(limit(lean_right + bell(r, 1.4), 6))", "right = int(lean_right + bell(r, 4))"),
    ("moves.py", "        yield -right, -down, 0, 50", "        yield right, down, 0, 50"),
    ("moves.py", "    far = r.randint(6, 12)", "    far = r.randint(3, 12)"),
    ("moves.py", "    wheel = r.choice((-1, 1))", "    wheel = 0"),
    ("moves.py", "    if dice < 0.40:", "    if dice < 0.55:"),
    ("moves.py", '    "HUMAN": human,\n', ""),
    # light.py
    ("light.py", "min(255, int(part * by))", "int(part * by)"),
    ("light.py", "                self._until += ms\n", "                self._until += 0\n"),
    ("light.py", "math.sin(now % period / period", "math.sin(now % 7 / period"),
    ("light.py", "    for by in (8, 4, 1.6):", "    for by in (1, 1, 1):"),
    ("light.py", "        if color != self._color:\n            self._color = color\n            self._put(color)", "        if self._color is None:\n            self._color = color\n            self._put(color)"),
    # saved.py
    ("saved.py", "memory[0] if memory[0] < modes else 0", "memory[0]"),
    ("saved.py", "memory[2] if memory[2] < levels else 0", "memory[2]"),
    ("saved.py", "self.lit = memory[1] != 0", "self.lit = memory[1] == 1"),
    ("saved.py", "            if self._memory[place] != value:", "            if True:"),
    ("saved.py", "        self._write(255, 255, 255)", "        self._write(255, 0, 255)"),
    ("saved.py", "self._write(self.mode, int(self.lit), self.level)", "self._write(self.mode, int(self.lit), 0)"),
    # mouse.py
    ("mouse.py", "d.usage_page == 0x01 and d.usage == 0x02", "True"),
    ("mouse.py", "part & 0xFF", "abs(part)"),
    ("mouse.py", "bytes([0] + [", "bytes([1] + ["),
    # jiggler.py
    ("jiggler.py", "            self._go_back(awake, now)\n", ""),
    ("jiggler.py", "            self._due = now + int(self._break() * 0.3)\n", ""),
    ("jiggler.py", "        except OSError:", "        except KeyError:"),
    ("jiggler.py", "        self._away[0] += right\n", ""),
    ("jiggler.py", "        self._away[1] += down\n", ""),
    ("jiggler.py", "            self._light.stop()\n", "            pass\n"),
    ("jiggler.py", "kind == \"tap\" and number < 3", "kind == \"tap\" and number < 4"),
    ("jiggler.py", "(1 if number == 1 else -1)", "1"),
    ("jiggler.py", "            self.paused = not self.paused\n", ""),
    ("jiggler.py", "            if self.paused or self.mode not in moves.MOVES:", "            if self.mode not in moves.MOVES:"),
    ("jiggler.py", "            saved.level = (saved.level + 1) % len(config.BRIGHTNESS)", "            saved.level = min(saved.level + 1, 2)"),
    ("jiggler.py", "            saved.forget()\n", ""),
    ("jiggler.py", "            seconds *= 2 + self._r.random() * 3", "            seconds *= 9"),
    ("jiggler.py", "self._r.random() < config.LONG_BREAK", "self._r.random() < 0"),
    ("jiggler.py", "shortest + self._r.random() * (longest - shortest)", "longest"),
    ("jiggler.py", "            self.moves += 1\n", ""),
    ("jiggler.py", "        if not self._saved.lit:\n            return lights.DARK\n", ""),
    ("jiggler.py", "        if hold == 1:\n            return AMBER", "        if hold == 1:\n            return RED"),
    ("jiggler.py", "return breath * 2, breath, 0", "return breath, breath * 2, 0"),
    ("jiggler.py", "return 0, 0, breath + 1", "return 0, 0, 1"),
    ("jiggler.py", "            self._steps = None\n            self._due = now + self._break()\n        if self._button.hold:", "            pass\n        if self._button.hold:"),
    ("jiggler.py", "            self._trip = [0, 0]\n        try:", "        try:"),
    # screen.py
    ("screen.py", 'mode = "PAUSED" if cat.paused else cat.mode', "mode = cat.mode"),
    ("screen.py", "seconds // 60 % 60", "seconds // 60"),
    ("screen.py", '"" if cat.lit else "  dark"', '""'),
    ("screen.py", "(now - started) // 1000", "(now - started) // 100"),
    # config.py
    ("config.py", '("GHOST", (3, 0, 4), 10, 45)', '("GHOST", (3, 0, 4), 10, 40)'),
    ("config.py", '    ("READING", (4, 3, 0), 8, 20),\n', ""),
    ("config.py", "HOLD_BRIGHTNESS = 3000", "HOLD_BRIGHTNESS = 4000"),
    ("config.py", "TAP_GAP = 400", "TAP_GAP = 150"),
]

# The tests most likely to notice, to try before all the others.
FIRST = {
    "boot.py": "PluggingIn",
    "code.py": "PluggingIn",
    "safemode.py": "Crashing",
    "button.py": "TheButton",
    "jiggler.py": "TheButton",
    "light.py": "TheLight",
    "saved.py": "Settings",
    "screen.py": "TheDisplay",
    "config.py": "ThePages",
}


def notice(number):
    """Runs the tests on a broken copy. Returns what they said, or None if they noticed nothing."""
    name, old, new = BREAKS[number]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        for part in ("device", "tests"):
            shutil.copytree(os.path.join(ROOT, part), os.path.join(folder, part), ignore=shutil.ignore_patterns("__pycache__"))
        for page in ("README.md", "CHEATSHEET.md"):
            shutil.copy(os.path.join(ROOT, page), folder)
        os.mkdir(os.path.join(folder, "docs"))
        shutil.copy(os.path.join(ROOT, "docs", "quickstart.html"), os.path.join(folder, "docs"))
        path = os.path.join(folder, "device", name)
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
        if text.count(old) != 1:
            return f"NOT BROKEN: found {text.count(old)} times"
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text.replace(old, new))
        try:
            tests = ["test_catsaway." + FIRST.get(name, "Moving"), "test_catsaway"]
            command = [sys.executable, "-B", "-m", "unittest", "-f"] + tests
            done = subprocess.run(command, cwd=os.path.join(folder, "tests"), capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            return "never came to an end"
        said = [line for line in done.stderr.split("\n") if line.startswith(("FAIL:", "ERROR:"))]
        return said[0] if done.returncode else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-j", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    parser.add_argument("pick", nargs="*")
    options = parser.parse_args()
    chosen = [n for n, b in enumerate(BREAKS) if not options.pick or any(word in b[0] + b[1] for word in options.pick)]
    missed = 0
    with concurrent.futures.ThreadPoolExecutor(options.j) as pool:
        for n, said in zip(chosen, pool.map(notice, chosen)):
            wrong = said is None or said.startswith("NOT BROKEN")
            missed += wrong
            if wrong:
                print(f"{BREAKS[n][0]}: {BREAKS[n][1].strip()[:80]!r}: {said or 'NOBODY NOTICED'}", flush=True)
    print(f"{len(chosen) - missed} of {len(chosen)} noticed")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
