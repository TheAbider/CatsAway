<p align="center">
  <img src=".github/assets/banner.png" alt="CatsAway" width="100%">
</p>
<p align="center">
  <strong>When the cat's away, the mouse will play.</strong>
</p>
<p align="center">
  Plug it in, and your computer sees an ordinary mouse that never sits still for long.
</p>
<p align="center">
  <a href="#features">Features</a> &bull;
  <a href="#quick-start">Quick Start</a> &bull;
  <a href="#modes">Modes</a> &bull;
  <a href="CHEATSHEET.md">Cheat Sheet</a> &bull;
  <a href="CHANGELOG.md">Changelog</a>
</p>
<p align="center">
  <a href="https://github.com/TheAbider/CatsAway/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/TheAbider/CatsAway/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/TheAbider/CatsAway/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/TheAbider/CatsAway?include_prereleases&color=6f42c1"></a>
  <img alt="CircuitPython 9 or newer" src="https://img.shields.io/badge/CircuitPython-9%2B-3776ab?logo=micropython&logoColor=white">
  <img alt="License MIT" src="https://img.shields.io/badge/license-MIT-green">
</p>

---

CatsAway turns an [Adafruit Trinkey QT2040](https://www.adafruit.com/product/5056), a tiny USB stick, into a mouse jiggler: every now and then the pointer moves a little, so the screen doesn't lock and the computer doesn't doze off while you're away from the desk.

There's nothing to install on the computer. No app, no driver, no drive letter: just a mouse.

![One button does it all](docs/images/button.png)

## Features

**Seven ways to move.** From a nudge of a pixel or two that you won't notice, to a hand resting on the mouse, to a wiggle you can see from across the room.

**One button for everything.** Tap for the next mode, hold to pause, to change the brightness, or to start fresh. While you hold, the light shows what letting go will do.

**The pointer stays put.** However long it runs, the pointer never wanders more than about 60 pixels from where you left it. GHOST and WIGGLE come back to the exact pixel.

**No rhythm.** Every break has a different length, and now and then one is a lot longer, like someone who stepped away.

**Sleep is still sleep.** When you put the computer to sleep, the stick leaves it alone. Once it's awake again, the stick carries on by itself.

**It remembers.** Mode, brightness, and whether the light is on survive unplugging.

**A display, if you like.** Plug a small OLED into the STEMMA QT port, and it shows the mode, the number of moves, and the time.

## Quick Start

You need a Trinkey QT2040, or an [Adafruit QT Py RP2040](https://www.adafruit.com/product/4900) and a USB-C cable.

> [!NOTE]
> Version 3 is a complete rewrite. It passes all its tests on a simulated stick but hasn't run on a real one yet, so it's marked as a beta. If you'd rather have the version that has, take [2.0.0](https://github.com/TheAbider/CatsAway/releases/tag/v2.0.0).

1. **Start the loader.** Hold the button while you plug the stick in. A drive called `RPI-RP2` shows up.
2. **Install CircuitPython.** Download the latest stable version for the [Trinkey](https://circuitpython.org/board/adafruit_qt2040_trinkey/) or the [QT Py](https://circuitpython.org/board/adafruit_qtpy_rp2040/), and drag the `.uf2` file onto that drive. The stick restarts, and a drive called `CIRCUITPY` shows up.
3. **Copy CatsAway.** Download [this repo](https://github.com/TheAbider/CatsAway/archive/refs/heads/master.zip), and copy everything inside its `device` folder onto `CIRCUITPY`. Let it replace `code.py`. That's all of it: no libraries needed.
4. **Eject the drive, unplug the stick, and plug it back in.** The light blinks yellow, turns white, runs through its colors, and settles on green. From now on, your computer sees a mouse and nothing else.

To check that it works, tap until the light is cyan (WIGGLE) and watch the pointer.

## Modes

Tap the button to go through them. The light shows which one you're in.

| Mode | Light | What the pointer does | How often |
|---|---|---|---|
| **STEALTH** | green | A nudge of 1 to 3 pixels in any direction. | every 30 to 120 s |
| **NATURAL** | blue | A short burst of small steps, like a hand resting on the mouse. | every 5 to 30 s |
| **GHOST** | purple | Out, a short stop, and back to exactly the same pixel. | every 10 to 45 s |
| **WIGGLE** | cyan | A quick back and forth that you can see. Good for testing. | every 2 to 5 s |
| **READING** | yellow | A few ticks of the scroll wheel, with a little drift. | every 8 to 20 s |
| **HUMAN** | white | A mix of all of the above, mostly the small ones. | every 8 to 40 s |
| **OFF** | breathes blue | Nothing at all. | never |

![Where the pointer goes](docs/images/moves.png)

## The Button

| Do this | The light | What happens |
|---|---|---|
| Tap | flashes in the new color | Next mode |
| Tap twice | flashes in the new color | Back one mode |
| Tap three times | blinks white | Light off, or on again |
| Hold for 1 second | amber | Pause, or carry on |
| Hold for 3 seconds | pulses magenta | Brightness: low, medium, high |
| Hold for 6 seconds | red | Start fresh: STEALTH, low, light on |

Let go when the light has the color you want. The [cheat sheet](CHEATSHEET.md) has all of this on one page to print.

## Changing Files Later

Normally the stick hides its drive. To get it back, **plug the stick in first, then press the button** in the first two or three seconds, while the light blinks yellow or turns white. `CIRCUITPY` shows up, and you can edit away. When you're done, eject the drive and plug the stick in again.

Don't hold the button *while* plugging in: that starts the loader from step 1.

## Make It Yours

Everything you might want to change is in [`config.py`](device/config.py):

| Setting | What it does |
|---|---|
| `IDENTITY` | The name and IDs the computer sees. Eight more common mice are listed; keep one line active. |
| `MODES` | The order of the modes, their colors, and how long the breaks are. |
| `LONG_BREAK` | How many breaks are much longer than usual. |
| `LEASH` | How far the pointer may wander. |
| `BRIGHTNESS` | How bright low, medium, and high are. |
| `TAP_GAP`, `HOLD_...` | How fast taps have to be, and how long the holds take. |

To add a mode, write a function in [`moves.py`](device/moves.py), add it to the list at the bottom, and give it a line in `MODES` under the same name.

**With a display:** connect a 128x32 OLED with an SSD1306 chip to the STEMMA QT port. From the [CircuitPython libraries](https://circuitpython.org/libraries), copy `adafruit_displayio_ssd1306.mpy` and the `adafruit_display_text` folder into the `lib` folder on `CIRCUITPY`.

## Good to Know

**Is it your computer?** If it belongs to your employer, their rules apply, and some don't allow jigglers. The stick uses the name of a common mouse, but it isn't invisible: its serial number comes from its own chip.

**The brand names** in `config.py` belong to their owners. CatsAway has nothing to do with any of them.

## Troubleshooting

| What you see | What to do |
|---|---|
| The light never comes on | Check that you installed CircuitPython for your exact board, and try another USB port. |
| The colors run, but the pointer doesn't move | Tap to cyan and wait 5 seconds. If the light breathes amber, it's paused: hold for a second. |
| `CIRCUITPY` doesn't show up | Plug in first, press after. If you see `RPI-RP2` instead, you pressed too early. |
| The computer still shows the old mouse name | Unplug the stick and plug it in again. The name only changes then. |
| Something is really stuck | Do steps 1 and 2 again, then copy the files again. |

## Coming From Version 2

Your settings carry over. To get to the drive, plug the stick in and press the button while the light blinks yellow, which works from CircuitPython 10 on. With an older one, do steps 1 and 2 first. (Version 2 told you to hold the button while plugging in. That never worked: it always starts the loader.) Then delete the old `boot.py` and `code.py`, and copy the new files.

## How It's Tested

The tests run the real files on a simulated stick, with a clock that makes an hour pass in a second: every mode, every gesture, two months of uptime, computers that fall asleep in the middle of a move. A second set breaks the program on purpose, one line at a time, to make sure the tests notice.

```
python -m unittest discover tests
python tests/breaks.py
```

CI also runs CatsAway in MicroPython, the language CircuitPython is built on, and compiles it with CircuitPython's own compiler.

## License

MIT. See [LICENSE](LICENSE).
