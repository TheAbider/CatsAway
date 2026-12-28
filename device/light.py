# What the light does. Also free of pins and clocks: `put` sets the color, the time comes from outside.
#
# A show is a series of (color, milliseconds). It plays by itself while everything else goes on.

import math

DARK = (0, 0, 0)


def scale(color, by):
    return tuple(min(255, int(part * by)) for part in color)


def blink(color, times, on=80, off=70):
    for _ in range(times):
        yield color, on
        yield DARK, off


def fade(color):
    """A bright flash of this color that dies down."""
    for by in (8, 4, 1.6):
        yield scale(color, by), 80


def sweep(colors):
    """Every color once, up and down. Plays after plugging in."""
    for color in colors:
        for step in (1, 2, 3, 4, 5, 6, 7, 8, 8, 7, 6, 5, 4, 3, 2, 1):
            yield scale(color, step * 0.8), 12
    yield DARK, 80


def wave(now, period):
    """Goes up and down between 0 and 1, once per period (both in milliseconds)."""
    return (math.sin(now % period / period * 2 * math.pi) + 1) / 2


class Light:
    def __init__(self, put):
        self._put = put
        self._color = None
        self._show = None
        self._until = 0

    def play(self, show, now):
        self._show, self._until = iter(show), now

    def stop(self):
        self._show = None

    def update(self, otherwise, now):
        """Moves the show along. When none is playing, the light has the color `otherwise`."""
        while self._show is not None and now >= self._until:
            try:
                color, ms = next(self._show)
            except StopIteration:
                self._show = None
            else:
                self._set(color)
                self._until += ms
        if self._show is None:
            self._set(otherwise)

    def _set(self, color):
        if color != self._color:
            self._color = color
            self._put(color)
