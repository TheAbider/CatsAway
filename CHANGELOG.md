# Changelog

## 3.0.0 (2026-12-30)

The first version 3 that has run on a real stick, a Trinkey QT2040 with CircuitPython 10.2.1.

- If the chip itself crashes, the stick starts over. Before, CircuitPython stopped in its safe mode until somebody unplugged the stick. That's the new file `safemode.py`.

## 3.0.0-beta.1 (2026-12-27)

A rewrite with a new name: the Trinkey Mouse Jiggler is now **CatsAway**. The modes, the button, the colors, and your saved settings are the same as before. It's a beta because it has only run on a simulated stick so far.

### Fixed

- The stick could stop for good when the computer went to sleep or restarted. Now it waits, and carries on by itself.
- With CircuitPython 11, a move while the computer slept could wake it up. Now the stick leaves a sleeping computer alone.
- After a few days plugged in, quick taps got lost, because the clock it used gets coarser over time.
- Taps during a move were ignored, for up to three seconds.
- NATURAL could wander across the whole screen. Now the pointer stays within about 60 pixels of where you left it.
- The way back to the drive didn't work: holding the button while plugging in always starts the chip's loader. Now there's a moment after plugging in when a press keeps the drive on.
- The display stayed dark with CircuitPython 10 and newer, and with any version on the QT Py.
- The link to CircuitPython for the Trinkey was wrong.

### Changed

- No library needed any more: copy the files, and you're done.
- All settings are in one file, `config.py`.
- The program is split into small parts, with tests that run it on a simulated stick.
- If you press the button in the middle of a move, the pointer goes straight back to where the move began.
- If the program ever runs into an error, it starts over instead of stopping.
- It needs CircuitPython 9 or newer.

## 2.0.0 (2026-05-15)

The first public version, as the Trinkey Mouse Jiggler: seven modes, one button with six gestures, brightness levels, a pause, saved settings, and an optional display.
