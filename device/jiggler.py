# The part that decides: what the button does, when the pointer moves, what the light shows.
#
# It never waits. code.py calls step() a couple hundred times a second, and each call does whatever is due.

import config
import light as lights
import moves
from button import Button

AMBER = (40, 20, 0)
MAGENTA = (20, 0, 30)
GREEN = (0, 30, 0)
WHITE = (25, 25, 25)
RED = (90, 0, 0)


class Jiggler:
    def __init__(self, move, light, saved, r, now):
        """move(right, down, wheel) moves the pointer. r is the random module. Times are in milliseconds."""
        self._move = move
        self._light = light
        self._saved = saved
        self._r = r
        self._button = Button(config.TAP_GAP, (config.HOLD_PAUSE, config.HOLD_BRIGHTNESS, config.HOLD_RESET))
        self._away = [0, 0]  # how far the pointer is from where it started
        self._trip = [0, 0]  # how far the current move has taken it
        self._steps = None  # what's left of the current move
        self._due = now + self._break()
        self.paused = False
        self.moves = 0
        self._welcome(now)

    @property
    def mode(self):
        return config.MODES[self._saved.mode][0]

    @property
    def brightness(self):
        return config.BRIGHTNESS[self._saved.level][0]

    @property
    def lit(self):
        return self._saved.lit

    def step(self, contact, awake, now):
        """contact: is the button down? awake: is there a computer that takes mouse moves right now?"""
        gesture = self._button.update(contact, now)
        if gesture:
            self._go_back(awake, now)
            self._do(gesture, now)
            self._due = now + int(self._break() * 0.3)
        if awake:
            self._play(now)
        else:  # asleep, restarting, or off: leave it alone, and start over with a break once it's back
            self._steps = None
            self._due = now + self._break()
        if self._button.hold:
            self._light.stop()
        self._light.update(self._color(now), now)

    # What the button does

    def _do(self, gesture, now):
        kind, number = gesture
        saved = self._saved
        if kind == "tap" and number < 3:
            saved.mode = (saved.mode + (1 if number == 1 else -1)) % len(config.MODES)
            saved.save()
            color = config.MODES[saved.mode][1]
            bright = config.BRIGHTNESS[saved.level][1]
            show = lights.fade(lights.scale(color, bright)) if any(color) else lights.blink((8, 8, 8), 1, 100, 50)
        elif kind == "tap":
            saved.lit = not saved.lit
            saved.save()
            show = lights.blink(WHITE, 2, 60, 60)
        elif number == 1:
            self.paused = not self.paused
            show = lights.blink(AMBER if self.paused else GREEN, 2)
        elif number == 2:
            saved.level = (saved.level + 1) % len(config.BRIGHTNESS)
            saved.save()
            show = lights.blink(MAGENTA, saved.level + 1, 100, 100)
        else:
            saved.forget()
            self.paused = False
            show = lights.blink(RED, 1, 400, 200)
        self._light.play(show, now)

    # When the pointer moves

    def _break(self):
        """Milliseconds until the next move."""
        _, _, shortest, longest = config.MODES[self._saved.mode]
        seconds = shortest + self._r.random() * (longest - shortest)
        if self._r.random() < config.LONG_BREAK:
            seconds *= 2 + self._r.random() * 3
        return int(seconds * 1000)

    def _play(self, now):
        if now < self._due:
            return
        if self._steps is None:
            if self.paused or self.mode not in moves.MOVES:
                return
            self._steps = moves.MOVES[self.mode](self._r, self._away)
            self._trip = [0, 0]
        try:
            right, down, wheel, ms = next(self._steps)
        except StopIteration:
            self._steps = None
            self.moves += 1
            self._due = now + self._break()
        else:
            self._due = now + int(ms)
            self._send(right, down, wheel, now)

    def _send(self, right, down, wheel, now):
        try:
            self._move(right, down, wheel)
        except OSError:  # the computer went away in the middle of it
            self._steps = None
            self._due = now + self._break()
            return
        self._away[0] += right
        self._away[1] += down
        self._trip[0] += right
        self._trip[1] += down

    def _go_back(self, awake, now):
        """Interrupted in the middle of a move: straight back to where it began."""
        if self._steps is not None and awake:
            self._send(-self._trip[0], -self._trip[1], 0, now)
        self._steps = None

    # What the light shows

    def _welcome(self, now):
        if self._saved.lit:
            self._light.play(lights.sweep([color for _, color, _, _ in config.MODES if any(color)]), now)

    def _color(self, now):
        """The color of the light while no show is playing."""
        hold = self._button.hold
        if hold == 1:
            return AMBER
        if hold == 2:
            up = lights.wave(now, 450)
            return 12 + int(50 * up), 0, 14 + int(60 * up)
        if hold == 3:
            return RED
        if not self._saved.lit:
            return lights.DARK
        name, color, _, _ = config.MODES[self._saved.mode]
        breath = 1 + int(6 * lights.wave(now, 9700))
        if self.paused:
            return breath * 2, breath, 0
        if name not in moves.MOVES:
            return 0, 0, breath + 1
        bright = config.BRIGHTNESS[self._saved.level][1]
        return lights.scale(color, bright if self._steps is None else bright * 2)
