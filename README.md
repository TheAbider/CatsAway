# CatsAway

Mouse jiggler for the [Adafruit Trinkey QT2040](https://www.adafruit.com/product/5056), a small USB stick with a button and a light. The computer sees a normal USB mouse that moves a little every now and then, so the screen doesn't lock. There's nothing to install on the computer.

If yours is already set up, the [quick start](docs/images/quickstart.jpg) is all you need: one page to print or send to somebody. There's a [text version](CHEATSHEET.md) too.

It also runs on the [QT Py RP2040](https://www.adafruit.com/product/4900).

## Setup

1. Hold the BOOT button while you plug the stick in. A drive called `RPI-RP2` shows up.
2. Download CircuitPython for the [Trinkey](https://circuitpython.org/board/adafruit_qt2040_trinkey/) or the [QT Py](https://circuitpython.org/board/adafruit_qtpy_rp2040/) and drag the `.uf2` file onto that drive. The stick restarts and a drive called `CIRCUITPY` shows up.
3. Copy everything inside this repo's `device` folder onto `CIRCUITPY`.
4. Eject it, unplug it, and plug it back in.

The light ends up green. Tap BOOT until it's cyan and the pointer should move every few seconds.

## Modes

Tap to switch. The light shows which one is on.

| Mode | Light | What it does | How often |
|---|---|---|---|
| **STEALTH** | green | Moves 1 to 3 pixels | every 30 to 120 s |
| **NATURAL** | blue | A few small steps, like a hand resting on the mouse | every 5 to 30 s |
| **GHOST** | purple | Moves out and back to the same pixel | every 10 to 45 s |
| **WIGGLE** | cyan | Quick back and forth, for testing | every 2 to 5 s |
| **READING** | yellow | Scrolls a little | every 8 to 20 s |
| **HUMAN** | white | A mix of the others | every 8 to 40 s |
| **OFF** | breathes blue | Nothing | never |

The pointer stays within about 60 pixels of where you left it. When the computer goes to sleep, the stick doesn't wake it up.

<picture>
  <source media="(max-width: 600px)" srcset="docs/images/quickstart-phone.jpg">
  <img alt="Quick start: how to plug it in, the modes with their pointer paths, what the button does, and what to do if something's off." src="docs/images/quickstart.jpg">
</picture>

## Button

This is the one marked BOOT. The other one, RST, only restarts the stick.

| Do this | The light | What happens |
|---|---|---|
| Tap | flashes in the new color | Next mode |
| Tap twice | flashes in the new color | Back one mode |
| Tap three times | blinks white | Light off, or on again |
| Hold for 1 second | amber | Pause, or carry on |
| Hold for 3 seconds | magenta | Brightness: low, medium, high |
| Hold for 6 seconds | red | Reset |

Let go when the light has the color you want. The mode, the brightness, and whether the light is on are remembered when you unplug it.

## Changing things

Settings are in [`config.py`](device/config.py): the mouse name the computer sees, the timing of each mode, how far the pointer can wander, and the brightness.

The drive is hidden once the stick is running. To get it back, plug the stick in, then press BOOT within two or three seconds, while the light is yellow or white. Don't hold it while plugging in, that starts the loader from step 1.

If you connect a 128x32 SSD1306 display to the STEMMA QT port, it shows the mode, the number of moves, and the time. It needs `adafruit_displayio_ssd1306.mpy` and the `adafruit_display_text` folder from the [CircuitPython libraries](https://circuitpython.org/libraries) in `CIRCUITPY/lib`.

## Case

[This printed cover](https://www.printables.com/model/533853-adafruit-trinkey-qt2040-case) by Spacehuhn fits the Trinkey. In white or see-through plastic it also blends the light into one color. It needs four M2.5 screws, 4 mm long.

## If it doesn't work

| What you see | What to do |
|---|---|
| The light never comes on | Check that you installed CircuitPython for your exact board, and try another USB port |
| The pointer doesn't move | If the light breathes amber, it's paused. Hold the button for a second |
| The computer still shows the old mouse name | Unplug the stick and plug it back in |
| Something else | Do the setup again from step 1 |

## Coming from version 2

Your settings carry over. Get to the drive as above (with CircuitPython 9 or older, do steps 1 and 2 first), delete the old `boot.py` and `code.py`, and copy the new files.

## Before you use it at work

Some employers don't allow these. It uses the name of a common mouse, but its serial number comes from its own chip, so it can be found.

## Tests

`python -m unittest discover tests`

MIT license. The mouse brands in `config.py` belong to their owners.
