"""python -m unittest discover tests"""

import os
import re
import sys
import unittest
from random import Random

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stick import Stick  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "device"))
import config  # noqa: E402
import moves  # noqa: E402
from light import scale  # noqa: E402

sys.path.pop(0)
MODES = [m[0] for m in config.MODES]
MINUTE = 60
READY = 4000  # by then the white light and the welcome are over
DAYS = 24 * 3600 * 1000


def stick(mode="STEALTH", lit=1, level=0, seed=1, **more):
    return Stick(Random(seed), memory=(MODES.index(mode), lit, level), **more)


def groups(reports):
    """The reports of one move belong together: they're less than a second apart."""
    out = []
    for r in reports:
        if out and r[0] - out[-1][-1][0] < 1000:
            out[-1].append(r)
        else:
            out.append([r])
    return out


def total(reports):
    return sum(r[1] for r in reports), sum(r[2] for r in reports)


def color(s, when):
    """The color of the light at this moment."""
    return [c for at, c in s.lights if at <= when][-1]


def mode(s):
    return MODES[s.memory[0]]


class PluggingIn(unittest.TestCase):
    def test_the_computer_sees_a_mouse_and_nothing_else(self):
        s = stick().plug_in(10)
        self.assertEqual(s.hidden, ["drive", "serial", "midi"])
        self.assertEqual(s.offered, ("mouse",))
        self.assertEqual(s.identity, config.IDENTITY)
        self.assertIsNone(s.boot_error or s.error)

    def test_a_press_while_the_light_is_white_keeps_the_drive(self):
        s = stick().press((700, 100)).plug_in(10)
        self.assertEqual(color(s, 600), (20, 20, 20))
        self.assertEqual((s.hidden, s.identity), ([], None))
        self.assertEqual(color(s, 900), (0, 40, 0))
        self.assertIsNone(s.boot_error or s.error)

    def test_a_press_after_that_is_an_ordinary_tap(self):
        s = stick().press((READY, 80)).plug_in(10)
        self.assertIn("drive", s.hidden)
        self.assertEqual(mode(s), "NATURAL")

    def test_with_a_mistake_in_the_settings_the_drive_stays_on(self):
        s = stick(config={"IDENTITY": ("Logitech", 0x046D)}).plug_in(10)
        self.assertIsNotNone(s.boot_error)
        self.assertEqual(s.hidden, [])

    def test_the_other_board_has_a_switch_for_its_light(self):
        s = stick(light_switch=True).plug_in(10)
        self.assertEqual(color(s, 100), (20, 20, 20))
        self.assertEqual(color(s, 9000), (0, 4, 0))


class Moving(unittest.TestCase):
    def moves(self, mode, minutes=30, **more):
        s = stick(mode, **more).plug_in(minutes * MINUTE)
        self.assertIsNone(s.error)
        return [g for g in groups(s.reports) if g[-1][0] < s.now - 1000]  # the last one may have been cut off

    def test_stealth_nudges_one_to_three_pixels(self):
        found = self.moves("STEALTH", 60, stretch=10)
        self.assertGreater(len(found), 20)
        for g in found:
            (x, y), wheel = total(g), sum(r[3] for r in g)
            self.assertEqual((len(g), wheel), (1, 0))
            self.assertTrue(1 <= max(abs(x), abs(y)) <= 3, (x, y))

    def test_natural_moves_in_small_steps(self):
        found = self.moves("NATURAL", stretch=2)
        self.assertGreater(len(found), 60)
        for g in found:
            self.assertLessEqual(len(g), 22)
            self.assertLessEqual(max(max(abs(r[1]), abs(r[2])) for r in g), 6)
        self.assertGreater(max(len(g) for g in found), 12)

    def test_ghost_comes_back_to_the_same_pixel(self):
        found = self.moves("GHOST", stretch=2)
        self.assertGreater(len(found), 30)
        for g in found:
            self.assertEqual(total(g), (0, 0))
            self.assertGreater(len(g), 6)

    def test_wiggle_is_a_back_and_forth_you_can_see(self):
        for g in self.moves("WIGGLE", 10):
            self.assertEqual(total(g), (0, 0))
            self.assertIn(len(g), (4, 6, 8))
            self.assertTrue(all(6 <= abs(r[1]) + abs(r[2]) <= 12 and 0 in r[1:3] for r in g), g)

    def test_reading_turns_the_wheel(self):
        for g in self.moves("READING", stretch=4):
            wheel = [r[3] for r in g if r[3]]
            self.assertIn(len(wheel), (2, 3, 4, 5))
            self.assertEqual(len(set(wheel)), 1)
            self.assertLessEqual(max(max(abs(r[1]), abs(r[2])) for r in g), 2)

    def test_human_mixes_all_of_them(self):
        r, kinds = Random(3), {}
        for _ in range(4000):
            name = moves.human(r, [0, 0]).__name__
            kinds[name] = kinds.get(name, 0) + 1 / 4000
        for name, share in (("stealth", 0.40), ("natural", 0.30), ("ghost", 0.15), ("reading", 0.10), ("wiggle", 0.05)):
            self.assertAlmostEqual(kinds[name], share, delta=0.03)

    def test_off_means_off(self):
        self.assertEqual(self.moves("OFF", 60, stretch=20), [])

    def test_breaks_are_as_long_as_the_settings_say(self):
        for name, _, shortest, longest in config.MODES[:-1]:
            found = self.moves(name, 90 if longest > 30 else 45, stretch=6)
            breaks = [(b[0][0] - a[-1][0]) / 1000 for a, b in zip(found, found[1:])]
            usual = sorted(b for b in breaks if b <= longest + 0.6)
            self.assertGreaterEqual(usual[0], shortest, name)
            self.assertLess(usual[0], shortest + (longest - shortest) * 0.2, name)
            self.assertGreater(usual[-1], longest - (longest - shortest) * 0.2, name)
            self.assertLessEqual(max(breaks), longest * 5 + 0.6, name)

    def test_seven_breaks_in_a_hundred_are_long(self):
        found = self.moves("WIGGLE", 180, seed=5, stretch=6)
        breaks = [(b[0][0] - a[-1][0]) / 1000 for a, b in zip(found, found[1:])]
        self.assertGreater(len(breaks), 1500)
        self.assertAlmostEqual(sum(b > 5.1 for b in breaks) / len(breaks), 0.065, delta=0.02)

    def test_the_pointer_stays_near_where_you_left_it(self):
        for name in ("STEALTH", "NATURAL", "READING", "HUMAN"):
            r, away, far = Random(name), [0, 0], 0
            for _ in range(20000):  # a week or more
                for x, y, _, _ in moves.MOVES[name](r, away):
                    away[0] += x
                    away[1] += y
                far = max(far, abs(away[0]), abs(away[1]))
            self.assertLessEqual(far, config.LEASH + 6 + 18 * 4, name)
            if name in ("STEALTH", "NATURAL", "READING"):
                self.assertLessEqual(far, config.LEASH + 6, name)
                self.assertGreater(far, 20, name)

    def test_the_stick_itself_keeps_count_of_where_the_pointer_is(self):
        s = stick("NATURAL", seed=2, stretch=8).plug_in(6 * 3600)
        x = y = far = 0
        for _, right, down, _ in s.reports:
            x, y = x + right, y + down
            far = max(far, abs(x), abs(y))
        self.assertGreater(len(s.reports), 5000)
        self.assertLessEqual(far, config.LEASH + 6)

    def test_bell_has_the_spread_it_says(self):
        r = Random(4)
        values = [moves.bell(r, 2) for _ in range(20000)]
        mean = sum(values) / len(values)
        self.assertAlmostEqual(mean, 0, delta=0.06)
        self.assertAlmostEqual((sum((v - mean) ** 2 for v in values) / len(values)) ** 0.5, 2, delta=0.06)


class TheButton(unittest.TestCase):
    def after(self, *presses, start="STEALTH", seconds=20, **more):
        s = stick(start, **more).press(*presses).plug_in(seconds)
        self.assertIsNone(s.error)
        return s

    def test_a_tap_goes_to_the_next_mode(self):
        for n, name in enumerate(MODES):
            self.assertEqual(mode(self.after((READY, 80), start=name)), MODES[(n + 1) % 7])

    def test_two_taps_go_back_one(self):
        for n, name in enumerate(MODES):
            self.assertEqual(mode(self.after((READY, 80), (READY + 200, 80), start=name)), MODES[n - 1])

    def test_the_second_tap_may_take_its_time(self):
        self.assertEqual(mode(self.after((READY, 80), (READY + 400, 80))), "OFF")
        self.assertEqual(mode(self.after((READY, 80), (READY + 472, 80))), "OFF")  # just in time

    def test_a_tap_right_before_a_hold_is_forgotten(self):
        s = self.after((READY, 80), (READY + 250, 1300), start="WIGGLE", seconds=120)
        self.assertEqual(mode(s), "WIGGLE")
        self.assertEqual([r for r in s.reports if r[0] > READY + 1600], [])

    def test_slow_taps_count_one_by_one(self):
        self.assertEqual(mode(self.after((READY, 80), (READY + 600, 80), (READY + 1200, 80))), "WIGGLE")

    def test_three_taps_turn_the_light_off_and_on(self):
        three = [(READY + n * 200, 80) for n in range(3)]
        s = self.after(*three)
        self.assertEqual((mode(s), s.memory[1], color(s, 20000)), ("STEALTH", 0, (0, 0, 0)))
        self.assertEqual(color(self.after(*three, lit=0), 20000), (0, 4, 0))

    def test_a_second_pauses_and_another_one_carries_on(self):
        s = self.after((READY, 1300), start="WIGGLE", seconds=600)
        self.assertEqual([r for r in s.reports if r[0] > READY + 1330], [])
        self.assertEqual(list(s.memory.values), [3, 1, 0])
        s = self.after((READY, 1300), (60000, 1300), start="WIGGLE", seconds=600)
        self.assertEqual([r for r in s.reports if READY + 1330 < r[0] < 61000], [])
        self.assertGreater(len([r for r in s.reports if r[0] > 61000]), 200)

    def test_a_pause_ends_when_the_stick_is_plugged_in_again(self):
        s = self.after((READY, 1300), start="WIGGLE", seconds=60)
        s.plug_in(600)
        self.assertGreater(len(s.reports), 200)

    def test_three_seconds_change_the_brightness(self):
        for before, after in ((0, 1), (1, 2), (2, 0)):
            s = self.after((READY, 3400), level=before)
            self.assertEqual(s.memory[2], after)
            self.assertEqual(color(s, 20000), scale((0, 4, 0), config.BRIGHTNESS[after][1]))

    def test_six_seconds_forget_everything(self):
        s = self.after((READY, 6500), start="GHOST", lit=0, level=2)
        self.assertEqual(s.memory.values, [255, 255, 255])
        self.assertEqual(color(s, 20000), (0, 4, 0))
        self.assertIsNone(s.error)
        s.plug_in(10)
        self.assertEqual(color(s, s.now), (0, 4, 0))

    def test_the_color_says_what_letting_go_will_do(self):
        s = self.after((READY, 7000))
        self.assertEqual(color(s, READY + 900), (0, 4, 0))
        self.assertEqual(color(s, READY + 1100), (40, 20, 0))
        self.assertEqual(color(s, READY + 2900), (40, 20, 0))
        red, green, blue = color(s, READY + 3500)
        self.assertTrue(green == 0 and red >= 12 and blue >= 14)
        self.assertEqual(color(s, READY + 6100), (90, 0, 0))

    def test_letting_go_just_before_a_second_is_still_a_tap(self):
        self.assertEqual(mode(self.after((READY, 990))), "NATURAL")
        self.assertEqual(mode(self.after((READY, 1005))), "STEALTH")

    def test_a_bouncing_contact_is_one_tap(self):
        self.assertEqual(mode(self.after((READY, 4), (READY + 9, 70), (READY + 84, 4))), "NATURAL")

    def test_a_tiny_glitch_is_no_tap(self):
        self.assertEqual(mode(self.after((READY, 8))), "STEALTH")

    def test_a_tap_in_the_middle_of_a_move_counts(self):
        quiet = stick("READING").plug_in(120)
        g = max(groups(quiet.reports), key=lambda g: g[-1][0] - g[0][0])
        middle = (g[0][0] + g[-1][0]) // 2
        self.assertGreater(g[-1][0] - g[0][0], 600)
        for shift in range(-200, 200, 50):
            self.assertEqual(mode(self.after((middle + shift, 40), start="READING", seconds=125)), "HUMAN")

    def test_a_tap_during_the_light_show_counts(self):
        self.assertEqual(mode(self.after((READY, 60), (READY + 560, 40))), "GHOST")
        self.assertEqual(mode(self.after((1900, 60))), "NATURAL")

    def test_a_new_mode_starts_soon(self):
        for seed in range(6):
            s = self.after((READY, 80), start="STEALTH", seed=seed, seconds=200)
            first = [r for r in s.reports if r[0] > READY + 500][0][0] - READY
            self.assertLess(first, 500 + 30000 * 0.3 * 5 + 1000)

    def test_it_still_works_after_two_months(self):
        for days in (3, 60):
            up = {"uptime": days * DAYS + 12345}
            self.assertEqual(mode(self.after((READY, 60), **up)), "NATURAL")
            self.assertEqual(mode(self.after((READY, 60), (READY + 200, 60), **up)), "OFF")
            s = self.after((READY, 3400), start="WIGGLE", seconds=60, **up)
            self.assertEqual(s.memory[2], 1)
            self.assertGreater(len(s.reports), 20)

    def test_interrupted_it_goes_straight_back(self):
        for name in ("GHOST", "NATURAL", "WIGGLE"):
            tried = 0
            for g in groups(stick(name, seed=7).plug_in(300).reports)[:8]:
                begin, end = g[0][0], g[-1][0]
                if end - begin < 250:
                    continue
                press = (begin + end) // 2 - 460  # recognized when it's clear that no second tap follows
                s = self.after((press, 50), start=name, seed=7, seconds=end / 1000 + 1)
                cut = [r for r in s.reports if begin <= r[0] <= end]
                self.assertLess(len(cut), len(g) + 1)
                self.assertEqual(total(cut), (0, 0), name)
                tried += 1
            self.assertGreater(tried, 1, name)


class Settings(unittest.TestCase):
    def test_they_survive_unplugging(self):
        s = stick().press((READY, 80), (READY + 1000, 80), (READY + 2000, 3400)).plug_in(20)
        s.pressed = []
        s.plug_in(20)
        self.assertEqual(s.memory.values, [2, 1, 1])
        self.assertEqual(color(s, s.now), scale((3, 0, 4), 2.5))

    def test_what_version_2_saved_is_still_good(self):
        s = Stick(Random(1), memory=(5, 0, 2)).plug_in(20)
        self.assertEqual(color(s, 19000), (0, 0, 0))
        s = Stick(Random(1), memory=(5, 1, 2)).plug_in(20)
        self.assertEqual(color(s, 7000), scale((3, 3, 3), 5))

    def test_nonsense_in_the_memory_is_a_new_start(self):
        for junk in ((255, 255, 255), (7, 9, 3), (200, 255, 99)):
            s = Stick(Random(1), memory=junk).plug_in(20)
            self.assertIsNone(s.error)
            self.assertEqual(color(s, 19000), (0, 4, 0))

    def test_nothing_is_written_without_a_reason(self):
        self.assertEqual(stick("NATURAL").plug_in(600).memory.writes, 0)
        self.assertEqual(stick().press((READY, 80)).plug_in(600).memory.writes, 1)
        self.assertEqual(stick().press((READY, 1300)).plug_in(600).memory.writes, 0)


class TheComputer(unittest.TestCase):
    def test_a_sleeping_computer_is_left_alone(self):
        s = stick("WIGGLE")
        s.asleep = [(60000, 600000)]
        s.plug_in(700)
        self.assertIsNone(s.error)
        self.assertEqual((s.woken, [r for r in s.reports if 60000 <= r[0] < 602000]), (0, []))
        self.assertGreater(len([r for r in s.reports if r[0] >= 602000]), 20)

    def test_plugged_in_before_the_computer_starts(self):
        s = stick("WIGGLE")
        s.asleep = [(0, 90000)]
        s.plug_in(200)
        self.assertIsNone(s.error)
        self.assertGreater(len(s.reports), 20)

    def test_a_computer_that_takes_no_reports_for_a_while(self):
        s = stick("WIGGLE")
        s.jammed = [(60000, 90000)]
        s.plug_in(300)
        self.assertIsNone(s.error)
        self.assertGreater(len([r for r in s.reports if r[0] > 90000]), 50)

    def test_after_an_error_it_starts_over(self):
        s = stick("WIGGLE")
        s.faults = [30000]
        s.plug_in(120)
        self.assertEqual((str(s.error), s.restarts), ("something nobody thought of", 1))
        self.assertGreater(len([r for r in s.reports if r[0] > 40000]), 50)

    def test_with_the_drive_on_it_stops_so_you_can_read_the_error(self):
        s = stick("WIGGLE").press((700, 100))
        s.faults = [30000]
        s.plug_in(120)
        self.assertEqual((str(s.error), s.restarts), ("something nobody thought of", 0))


class Crashing(unittest.TestCase):
    def test_after_a_crash_of_the_chip_it_starts_over(self):
        for reason in ("HARD_FAULT", "BROWNOUT"):
            s = stick()
            self.assertTrue(s.crash(reason))
            self.assertGreaterEqual(s.now, 1000)  # not in a mad rush

    def test_who_asked_for_the_drive_gets_it(self):
        self.assertFalse(stick().crash("USER"))


class TheLight(unittest.TestCase):
    def test_every_mode_has_its_color(self):
        for name, base, _, _ in config.MODES[:-1]:
            for level, (_, bright) in enumerate(config.BRIGHTNESS):
                s = stick(name, level=level).plug_in(4)
                self.assertEqual(color(s, 3900), scale(base, bright), name)

    def test_off_breathes_blue_and_a_pause_breathes_amber(self):
        seen = {c for at, c in stick("OFF").plug_in(30).lights if at > READY}
        self.assertTrue(all(r == g == 0 and 2 <= b <= 8 for r, g, b in seen) and len(seen) >= 6, seen)
        seen = {c for at, c in stick().press((READY, 1300)).plug_in(40).lights if at > READY + 2000}
        self.assertTrue(all(b == 0 and r == 2 * g and 1 <= g <= 7 for r, g, b in seen) and len(seen) >= 6, seen)

    def test_switched_off_it_only_answers_the_button(self):
        s = stick("WIGGLE", lit=0).press((60000, 80)).plug_in(120)
        self.assertEqual({c for at, c in s.lights if 1500 <= at < 60000 or at > 61500}, {(0, 0, 0)})
        self.assertGreater(max(max(c) for at, c in s.lights if 60000 <= at <= 61500), 20)

    def test_a_new_mode_flashes_in_its_color(self):
        s = stick(lit=0).press((READY, 80)).plug_in(10)
        self.assertIn((0, 0, 40), [c for at, c in s.lights if at > READY])

    def test_a_show_takes_its_time(self):
        s = stick(level=1).press((READY, 3400)).plug_in(10)  # three blinks for HIGH
        shown = [color(s, READY + 3400 + 60 + 100 * n) for n in range(6)]
        self.assertEqual(shown, [(20, 0, 30), (0, 0, 0)] * 3)

    def test_a_hold_interrupts_the_show(self):
        s = stick().press((1600, 1300)).plug_in(10)  # the welcome goes on until 2.7 seconds
        self.assertEqual(color(s, 2650), (40, 20, 0))

    def test_colors_never_go_over_the_top(self):
        self.assertEqual(scale((40, 3, 0), 8), (255, 24, 0))


class TheDisplay(unittest.TestCase):
    def test_it_says_what_is_going_on(self):
        s = stick("WIGGLE", level=2, display=True, stretch=6).plug_in(3725)
        self.assertIsNone(s.error)
        title, line, count = [part.text for part in s.lines]
        self.assertEqual((title, line), ("CatsAway", "WIGGLE  HIGH"))
        self.assertRegex(count, r"^\d{3} moves  1h02m$")
        s = stick(lit=0, display=True).press((READY, 1300)).plug_in(20)
        self.assertEqual(s.lines[1].text, "PAUSED  LOW  dark")

    def test_it_runs_without_one(self):
        self.assertIsNone(stick().plug_in(10).lines)


class ThePages(unittest.TestCase):
    """The README and the cheat sheet have to say what the settings say."""

    def test_the_modes(self):
        for page in ("README.md", "CHEATSHEET.md"):
            with open(os.path.join(HERE, "..", page), encoding="utf-8") as f:
                text = f.read()
            rows = {m[1]: m[0] for m in re.finditer(r"^\|[^\n]*?\*\*([A-Z]+)\*\*[^\n]*$", text, re.M)}
            self.assertEqual(list(rows), MODES, page)
            for name, _, shortest, longest in config.MODES[:-1]:
                self.assertIn(f"{shortest} to {longest} s", rows[name], page)

    def test_the_quick_start(self):
        with open(os.path.join(HERE, "..", "docs", "quickstart.html"), encoding="utf-8") as f:
            rows = re.findall(r'class="name">([A-Z]+) .*?class="often">every (.*?)<', f.read())
        self.assertEqual(rows, [(m[0], f"{m[2]} to {m[3]} s") for m in config.MODES[:-1]])


if __name__ == "__main__":
    unittest.main()
