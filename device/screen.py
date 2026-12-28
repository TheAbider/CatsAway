# An optional 128x32 display (SSD1306) on the STEMMA QT port. Without one, or without its libraries, nothing happens.


def status(cat, seconds):
    """The three lines on the display."""
    mode = "PAUSED" if cat.paused else cat.mode
    return (
        "CatsAway",
        "{}  {}{}".format(mode, cat.brightness, "" if cat.lit else "  dark"),
        "{} moves  {}h{:02d}m".format(cat.moves, seconds // 3600, seconds // 60 % 60),
    )


def find():
    """The display, or None."""
    try:
        import board
        import displayio
        import terminalio
        import adafruit_displayio_ssd1306
        from adafruit_display_text import label
        from i2cdisplaybus import I2CDisplayBus

        displayio.release_displays()
        display = adafruit_displayio_ssd1306.SSD1306(I2CDisplayBus(board.STEMMA_I2C(), device_address=0x3C), width=128, height=32)
        lines = [label.Label(terminalio.FONT, text=" ", x=0, y=y) for y in (4, 16, 27)]
        group = displayio.Group()
        for line in lines:
            group.append(line)
        display.root_group = group
        return Screen(lines)
    except Exception:  # nothing plugged in, no libraries: both are fine
        return None


class Screen:
    def __init__(self, lines):
        self._lines = lines
        self._next = 0

    def update(self, cat, started, now):
        if now < self._next:
            return
        self._next = now + 500
        for line, text in zip(self._lines, status(cat, (now - started) // 1000)):
            if line.text != text:
                line.text = text
