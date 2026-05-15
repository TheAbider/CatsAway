# Quick Reference

Print this. Tape it inside a drawer. Done.

## Modes  —  tap the button to cycle

| Color        | Mode      | What it does                                                |
|--------------|-----------|--------------------------------------------------------------|
| dim green    | STEALTH   | 1-3 px nudge every 30-120 s. Basically invisible.            |
| dim blue     | NATURAL   | Hand-fidget bursts every 5-30 s.                             |
| dim purple   | GHOST     | Moves out and back, zero drift, every 10-45 s.               |
| dim cyan     | WIGGLE    | Quick back-and-forth every 2-5 s. Use this to test.          |
| dim yellow   | READING   | Scroll-wheel ticks + tiny drift every 8-20 s.                |
| dim white    | HUMAN     | Random mix of all of the above.                              |
| breathing    | OFF       | Paused. Slow breathing pulse, no movement.                   |

## Gestures

| Do this                           | LED feedback         | What happens                                |
|-----------------------------------|----------------------|---------------------------------------------|
| Tap                               | bright color pulse   | Next mode                                   |
| Double-tap (fast)                 | bright color pulse   | Previous mode                               |
| Triple-tap (fast)                 | white double-flash   | Toggle LED visibility (full visual stealth) |
| Hold ~1 second                    | solid **amber**      | Pause / resume current mode                 |
| Hold ~3 seconds                   | **magenta** pulse    | Cycle brightness — LOW / MED / HIGH         |
| Hold ~6 seconds                   | solid **red**        | Factory reset (wipes saved settings)        |

For any hold gesture: keep holding until the LED shows the color of the
action you want, then **release**. Release before the LED changes color
and it counts as a tap.

Multi-tap means **fast** — under half a second between taps. Pause longer
than that and each press is a separate single tap (which cycles modes
forward).

## Saved across power cycles

- Current mode
- Brightness level
- LED visibility

## Reset everything

Hold the button for 6 seconds until the LED turns solid red, then release.
The device restarts in STEALTH mode at brightness LOW with the LED on.

## If something feels wrong

- Unplug it. Plug it back in. (Solves 95 % of problems.)
- If the LED never lights up: try a different USB port or cable.
- If you want to edit the code: hold the button while plugging in. A drive
  named CIRCUITPY will appear in Explorer.
