# Trinkey Mouse Jiggler

A stealthy, feature-rich mouse jiggler that runs on the [Adafruit Trinkey QT2040](https://www.adafruit.com/product/5056) — a USB-stick form-factor RP2040 board. Also works unchanged on the [Adafruit QT Py RP2040](https://www.adafruit.com/product/4900).

Plug it in. Looks like a Logitech mouse to Windows. Keeps the machine awake. Done.

## Why it's hard to detect

- **Mouse only.** No mass-storage drive, no serial port, no MIDI device. Just a plain USB HID mouse.
- **Spoofed identity.** Enumerates as "Logitech USB Optical Mouse" with a real Logitech VID/PID (046D:C077, the B100). Several other identities included as one-line swaps in `boot.py`.
- **Randomized timing.** Every interval is randomized; ~7% of the time it inserts a much longer "stepped away" gap.
- **Human-like motion.** Gaussian-distributed velocities, per-burst directional bias, variable micro-pauses, exact pixel correction on ghost-mode returns so the cursor doesn't drift across the screen over hours.
- **Single-button surface.** No serial console, no shell — everything is operated from the one button on top.

## Modes

Cycle modes by tapping the button. The NeoPixel shows which one you're in.

| Mode      | LED color | Behavior                                                          |
|-----------|-----------|-------------------------------------------------------------------|
| `STEALTH` | green     | 1-3 px nudge in a random direction every 30-120 s. Invisible.     |
| `NATURAL` | blue      | Bursts of small steps with directional bias, every 5-30 s.        |
| `GHOST`   | purple    | Moves out, then exactly back. Zero net drift. Every 10-45 s.      |
| `WIGGLE`  | cyan      | Quick, visible back-and-forth every 2-5 s. Useful for testing.    |
| `READING` | yellow    | Scroll-wheel ticks + tiny drift every 8-20 s.                     |
| `HUMAN`   | white     | Weighted random mix of all of the above per movement.             |
| `OFF`     | breath    | Paused. Slow breathing pulse if the LED is visible.               |

## Controls

Everything is one button. Gestures:

| Gesture            | LED feedback while holding | Action                                          |
|--------------------|----------------------------|--------------------------------------------------|
| Tap                | bright pulse of mode color | next mode                                       |
| Double-tap         | bright pulse of mode color | previous mode                                   |
| Triple-tap         | white double-flash         | toggle LED visibility (full visual stealth)     |
| Hold ~1 s          | solid amber                | pause / resume current mode (not saved)         |
| Hold ~3 s          | magenta pulse              | cycle LED brightness — LOW / MED / HIGH         |
| Hold ~6 s          | solid red                  | factory reset (wipes saved mode/brightness/LED) |

The LED color while holding tells you which action will fire on release. Keep holding through amber → magenta → red to step up to the next action; release at the color you want. Release before amber appears and it counts as a tap.

Mode, brightness level, and LED-visibility persist across power cycles. Pause/resume does not (so unplug-replug always comes back active).

## Hardware

- **Adafruit Trinkey QT2040** — `https://www.adafruit.com/product/5056`. USB-A stick form factor with a NeoPixel, one button, and a STEMMA QT (I²C) port on the side.
- **(Optional)** Any I²C 128×32 SSD1306 OLED on the STEMMA QT port. If detected at boot, the code shows live status: current mode, pause flag, brightness level, movement count, uptime.

Also works on the **Adafruit QT Py RP2040** with no code changes.

## Setup

1. **Enter the bootloader.** With the Trinkey unplugged, hold the small button on top, then plug it into a USB port. Keep holding for a second or two. A drive named `RPI-RP2` will appear.

2. **Flash CircuitPython.** Download the latest stable UF2 for the Trinkey QT2040 from `https://circuitpython.org/board/adafruit_trinkey_qt2040/`. Drag the `.uf2` onto the `RPI-RP2` drive. The Trinkey will reboot and a new drive `CIRCUITPY` will appear.

3. **Install the library.** Download the CircuitPython library bundle matching the CircuitPython version you installed: `https://circuitpython.org/libraries`. Open the bundle's `lib/` folder and copy the `adafruit_hid` folder into `CIRCUITPY/lib/`. *(If you've got an OLED, also copy `adafruit_displayio_ssd1306.mpy` and the `adafruit_display_text` folder.)*

4. **Copy the code.** Drag `boot.py` and `code.py` from this repo onto the root of the `CIRCUITPY` drive. Overwrite the default `code.py` that ships with CircuitPython.

5. **Eject and replug.** This time, plug in **without** holding the button. The `CIRCUITPY` drive will not appear, no serial port shows up, and the device enumerates as `Logitech USB Optical Mouse` in Device Manager. The LED runs a short color sweep, then settles to the current mode color.

That's it. Tap to switch modes; the cursor stays alive.

## Getting back in to edit

`boot.py` deliberately disables the drive on a normal boot. Two ways to get back in:

- **Hold the button while plugging in.** Safety hatch. `CIRCUITPY` shows up like normal.
- **Double-tap the button quickly after a plug-in.** On RP2040 boards this re-enters the UF2 bootloader (the `RPI-RP2` drive) so you can re-flash CircuitPython entirely.

## Customization

- **USB identity** — edit `boot.py` and uncomment one of the `IDENTITY = ...` lines (Logitech variants, Microsoft, Dell, HP, Lenovo, Razer all included). Or supply your own VID/PID/strings.
- **Timing** — the `INTERVALS` dict at the top of `code.py` controls min/max seconds between movements per mode. Shorter = more active. Longer = more stealthy.
- **LED palette** — the `BASE_COLORS` dict sets each mode's idle color at brightness level `LOW`. The `BRIGHTNESS_LEVELS` tuple sets the multipliers for LOW / MED / HIGH.
- **Add a mode** — pick a new constant, drop a `BASE_COLORS`/`INTERVALS` entry, write a `jiggle_yours()` function, register it in `MOVERS`, bump `NUM_MODES`, and add a label to `MODE_NAMES`.

## Troubleshooting

- **Drive doesn't show up when I want to edit.** Unplug. Hold the button. Plug back in. Keep holding for ~2 s. Drive should appear.
- **LED never lights.** Check that you installed CircuitPython for the right board (Trinkey QT2040, not generic RP2040). Make sure `adafruit_hid` is in `CIRCUITPY/lib/`.
- **Boot animation runs but the cursor doesn't move.** Make sure `code.py` is at the root of `CIRCUITPY`, not inside a subfolder. Check that you're plugged into a port that supplies data, not power-only.
- **Wrong identity in Device Manager.** Make sure `boot.py` is at the root of `CIRCUITPY` and that the device was fully unplugged and replugged after copying it. `set_usb_identification` only takes effect on the next cold boot.
- **Want to reset everything.** Hold the button for 6 seconds. The LED goes red. Release; the NVM is wiped and the device restarts in `STEALTH` at brightness `LOW` with LED visible.

## License

MIT — do whatever you want with it.
