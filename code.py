# Mouse Jiggler v2 — Adafruit Trinkey QT2040 (also runs on QT Py RP2040)
#
# One button. A bunch of gestures. Seven movement personalities. NeoPixel
# feedback that you can turn fully off when you need it invisible.
#
# ── controls ────────────────────────────────────────────────────────────
#   TAP                next mode
#   DOUBLE-TAP         previous mode
#   TRIPLE-TAP         toggle LED visibility (full visual stealth)
#   HOLD ~1s   amber   pause / resume current mode (state not persisted)
#   HOLD ~3s   magenta cycle brightness LOW / MED / HIGH
#   HOLD ~6s   red     factory reset (wipes saved state)
#
# Release while holding to commit the action shown by the LED.
#
# ── modes ───────────────────────────────────────────────────────────────
#   STEALTH   green     1-3 px nudge every 30-120 s. Essentially invisible.
#   NATURAL   blue      Hand-fidget bursts every 5-30 s.
#   GHOST     purple    Out-and-back, zero net drift, every 10-45 s.
#   WIGGLE    cyan      Visible jiggle every 2-5 s. Useful for testing.
#   READING   yellow    Scroll-wheel ticks + tiny drift every 8-20 s.
#   HUMAN     white     Weighted random blend of all of the above.
#   OFF       breath    Paused. Slow breathing LED if visibility is on.
#
# Mode + brightness + LED visibility persist across power cycles in NVM.
# An optional 128x32 SSD1306 OLED on the STEMMA QT port shows live status.
#
# Only adafruit_hid is strictly required in /lib. OLED libraries (displayio,
# adafruit_displayio_ssd1306, adafruit_display_text) are auto-detected.

import time
import math
import random

import board
import digitalio
import microcontroller
import usb_hid
import neopixel_write
from adafruit_hid.mouse import Mouse


# ── hardware setup ──────────────────────────────────────────────────────

mouse = Mouse(usb_hid.devices)

# Some RP2040 boards gate the NeoPixel through a power pin; quietly skip if
# the board doesn't have one.
try:
    _neo_power = digitalio.DigitalInOut(board.NEOPIXEL_POWER)
    _neo_power.direction = digitalio.Direction.OUTPUT
    _neo_power.value = True
except AttributeError:
    pass

_neo_pin = digitalio.DigitalInOut(board.NEOPIXEL)
_neo_pin.direction = digitalio.Direction.OUTPUT
_neo_buf = bytearray(3)  # GRB

button = digitalio.DigitalInOut(board.BUTTON)
button.switch_to_input(pull=digitalio.Pull.UP)


def raw_pixel(r, g, b):
    _neo_buf[0] = g & 0xFF
    _neo_buf[1] = r & 0xFF
    _neo_buf[2] = b & 0xFF
    neopixel_write.neopixel_write(_neo_pin, _neo_buf)


# ── mode table ──────────────────────────────────────────────────────────

STEALTH, NATURAL, GHOST, WIGGLE, READING, HUMAN, OFF = range(7)
NUM_MODES = 7
MODE_NAMES = ("STEALTH", "NATURAL", "GHOST", "WIGGLE", "READING", "HUMAN", "OFF")

# Base LED color at brightness level 0 (LOW). Higher levels scale these up.
BASE_COLORS = {
    STEALTH: (0, 4, 0),
    NATURAL: (0, 0, 5),
    GHOST:   (3, 0, 4),
    WIGGLE:  (0, 4, 4),
    READING: (4, 3, 0),
    HUMAN:   (3, 3, 3),
    OFF:     (0, 0, 0),
}

# (min_seconds, max_seconds) between movement events
INTERVALS = {
    STEALTH: (30.0, 120.0),
    NATURAL: (5.0,  30.0),
    GHOST:   (10.0, 45.0),
    WIGGLE:  (2.0,  5.0),
    READING: (8.0,  20.0),
    HUMAN:   (8.0,  40.0),
    OFF:     (5.0,  5.0),
}

BRIGHTNESS_LEVELS = (1.0, 2.5, 5.0)
LEVEL_NAMES = ("LOW", "MED", "HIGH")


# ── persistence (NVM) ───────────────────────────────────────────────────
# byte 0 = mode  •  byte 1 = led_visible flag  •  byte 2 = brightness level
# Virgin flash reads as 0xFF; sanitized below.

def _nvm_load():
    m = microcontroller.nvm[0]
    v = microcontroller.nvm[1]
    b = microcontroller.nvm[2]
    if m >= NUM_MODES:
        m = STEALTH
    if b >= len(BRIGHTNESS_LEVELS):
        b = 0
    return m, (v != 0), b


def _nvm_set(i, v):
    if microcontroller.nvm[i] != v:
        microcontroller.nvm[i] = v


def save_state():
    _nvm_set(0, mode)
    _nvm_set(1, 1 if led_visible else 0)
    _nvm_set(2, brightness_level)


def factory_reset():
    for i in range(3):
        _nvm_set(i, 0xFF)
    raw_pixel(80, 0, 0)
    time.sleep(0.4)
    raw_pixel(0, 0, 0)
    time.sleep(0.2)
    microcontroller.reset()


mode, led_visible, brightness_level = _nvm_load()
paused = False
move_count = 0
boot_time = time.monotonic()


# ── LED rendering ───────────────────────────────────────────────────────

def show_mode_color():
    """Return the LED to its idle state for the current mode."""
    if not led_visible or paused or mode == OFF:
        raw_pixel(0, 0, 0)
        return
    r, g, b = BASE_COLORS[mode]
    mul = BRIGHTNESS_LEVELS[brightness_level]
    raw_pixel(int(r * mul), int(g * mul), int(b * mul))


def flash(r, g, b, n=2, on=0.08, off=0.07):
    for _ in range(n):
        raw_pixel(r, g, b)
        time.sleep(on)
        raw_pixel(0, 0, 0)
        time.sleep(off)
    show_mode_color()


def confirm_mode_change():
    """Bright pulse of the new mode color so the user gets feedback even when
    LED visibility is normally disabled."""
    r, g, b = BASE_COLORS[mode]
    if (r, g, b) == (0, 0, 0):
        flash(8, 8, 8, n=1, on=0.1, off=0.05)
        return
    mul = BRIGHTNESS_LEVELS[brightness_level]
    br, bg, bb = int(r * mul * 8), int(g * mul * 8), int(b * mul * 8)
    for k in (1.0, 0.5, 0.2):
        raw_pixel(min(255, int(br * k)),
                  min(255, int(bg * k)),
                  min(255, int(bb * k)))
        time.sleep(0.08)
    show_mode_color()


# ── RNG seeding (better entropy on first boot) ─────────────────────────

def seed_rng():
    s = int(time.monotonic_ns() & 0xFFFFFFFF)
    try:
        import analogio
        for name in ("A0", "A1", "A2", "A3"):
            try:
                a = analogio.AnalogIn(getattr(board, name))
                for _ in range(16):
                    s = (s * 1664525 + a.value) & 0xFFFFFFFF
                a.deinit()
                break
            except (AttributeError, ValueError, RuntimeError):
                continue
    except ImportError:
        pass
    try:
        uid = microcontroller.cpu.uid
        for byte in uid:
            s = (s ^ byte) * 2654435761 & 0xFFFFFFFF
    except Exception:
        pass
    random.seed(s)


# ── math helpers ────────────────────────────────────────────────────────

def gauss(mu=0.0, sigma=1.0):
    # Sum-of-6 uniforms is a fine approximation of N(0,1) for our needs.
    return mu + (sum(random.random() for _ in range(6)) - 3.0) * sigma


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def rand_delay():
    if paused or mode == OFF:
        return 1.0
    lo, hi = INTERVALS[mode]
    d = lo + random.random() * (hi - lo)
    if random.random() < 0.07:           # rare "stepped away" gap
        d *= 2.0 + random.random() * 3.0
    return d


# ── movement patterns ──────────────────────────────────────────────────

def jiggle_stealth():
    a = random.random() * 6.2832
    d = 1.0 + random.random() * 2.0
    dx = int(round(math.cos(a) * d))
    dy = int(round(math.sin(a) * d))
    if dx == 0 and dy == 0:
        dx = 1
    mouse.move(dx, dy)


def jiggle_natural():
    steps = random.randint(4, 16)
    bx, by = gauss(0, 1.5), gauss(0, 1.5)
    for i in range(steps):
        dx = int(clamp(bx + gauss(0, 2), -6, 6))
        dy = int(clamp(by + gauss(0, 2), -6, 6))
        mouse.move(dx, dy)
        p = 0.008 + random.random() * 0.04
        if i == 0 or i == steps - 1:
            p += random.random() * 0.03
        time.sleep(p)
    if random.random() < 0.3:
        time.sleep(0.05 + random.random() * 0.15)
        for _ in range(random.randint(2, 6)):
            mouse.move(random.randint(-4, 4), random.randint(-4, 4))
            time.sleep(0.01 + random.random() * 0.03)


def jiggle_ghost():
    tx, ty = 0, 0
    for _ in range(random.randint(6, 18)):
        dx, dy = random.randint(-4, 4), random.randint(-4, 4)
        tx += dx
        ty += dy
        mouse.move(dx, dy)
        time.sleep(0.008 + random.random() * 0.035)
    time.sleep(0.04 + random.random() * 0.2)
    rx, ry = -tx, -ty
    ret = random.randint(6, 18)
    for i in range(ret):
        if i < ret - 1:
            f = 1.0 / (ret - i)
            dx = int(round(rx * f + gauss(0, 0.5)))
            dy = int(round(ry * f + gauss(0, 0.5)))
        else:
            dx, dy = rx, ry           # exact pixel correction on last step
        rx -= dx
        ry -= dy
        mouse.move(dx, dy)
        time.sleep(0.008 + random.random() * 0.035)


def jiggle_wiggle():
    axis = random.choice((0, 1))
    amp = random.randint(6, 12)
    for _ in range(random.randint(2, 4)):
        if axis == 0:
            mouse.move(amp, 0)
            time.sleep(0.05 + random.random() * 0.03)
            mouse.move(-amp, 0)
            time.sleep(0.05 + random.random() * 0.03)
        else:
            mouse.move(0, amp)
            time.sleep(0.05 + random.random() * 0.03)
            mouse.move(0, -amp)
            time.sleep(0.05 + random.random() * 0.03)


def jiggle_reading():
    direction = random.choice((-1, 1))
    for _ in range(random.randint(2, 5)):
        mouse.move(0, 0, direction)              # one wheel tick
        time.sleep(0.15 + random.random() * 0.35)
        if random.random() < 0.4:
            mouse.move(random.randint(-2, 2), random.randint(-2, 2))
            time.sleep(0.05 + random.random() * 0.1)


def jiggle_human():
    r = random.random()
    if r < 0.40:
        jiggle_stealth()
    elif r < 0.70:
        jiggle_natural()
    elif r < 0.85:
        jiggle_ghost()
    elif r < 0.95:
        jiggle_reading()
    else:
        jiggle_wiggle()


MOVERS = {
    STEALTH: jiggle_stealth,
    NATURAL: jiggle_natural,
    GHOST:   jiggle_ghost,
    WIGGLE:  jiggle_wiggle,
    READING: jiggle_reading,
    HUMAN:   jiggle_human,
}


def do_jiggle():
    global move_count
    fn = MOVERS.get(mode)
    if fn is None:
        return
    # Optional "wake" pulse: brief brighten right before moving, then back.
    if led_visible and not paused and BASE_COLORS[mode] != (0, 0, 0):
        r, g, b = BASE_COLORS[mode]
        mul = BRIGHTNESS_LEVELS[brightness_level]
        raw_pixel(min(255, int(r * mul * 2)),
                  min(255, int(g * mul * 2)),
                  min(255, int(b * mul * 2)))
    fn()
    move_count += 1
    show_mode_color()


# ── OFF / paused idle breathing ────────────────────────────────────────

_breath_t0 = time.monotonic()


def idle_breathe():
    if not led_visible:
        raw_pixel(0, 0, 0)
        return
    s = (math.sin((time.monotonic() - _breath_t0) * 0.65) + 1.0) * 0.5
    v = int(s * 6) + 1
    if paused:
        raw_pixel(v * 2, v, 0)        # amber breath = paused
    else:
        raw_pixel(0, 0, v + 1)        # cool blue breath = OFF mode


# ── single-button gesture machine ──────────────────────────────────────

CLICK_GAP   = 0.40   # multi-click window
HOLD_PAUSE  = 1.0
HOLD_BRIGHT = 3.0
HOLD_RESET  = 6.0

_btn_down_at = None
_hold_phase  = 0          # 0 idle, 1 pause-armed, 2 bright-armed, 3 reset-armed
_clicks      = 0
_last_release = -10.0
next_at      = 0.0        # set after seed/boot below


def _hold_feedback(phase, elapsed):
    if phase == 1:
        raw_pixel(40, 20, 0)                                # amber
    elif phase == 2:
        v = (math.sin(elapsed * 14.0) + 1.0) * 0.5
        raw_pixel(int(50 * v) + 12, 0, int(60 * v) + 14)    # magenta pulse
    elif phase == 3:
        raw_pixel(90, 0, 0)                                 # red


def _exec_clicks(count):
    global mode, led_visible
    if count == 1:
        mode = (mode + 1) % NUM_MODES
        save_state()
        confirm_mode_change()
    elif count == 2:
        mode = (mode - 1) % NUM_MODES
        save_state()
        confirm_mode_change()
    else:  # 3+
        led_visible = not led_visible
        save_state()
        if led_visible:
            flash(25, 25, 25, n=2, on=0.06, off=0.06)
        else:
            flash(15, 15, 15, n=2, on=0.05, off=0.05)
        show_mode_color()


def _exec_hold(phase):
    global paused, brightness_level
    if phase == 1:
        paused = not paused
        if paused:
            flash(40, 20, 0, n=2, on=0.08, off=0.07)
        else:
            flash(0, 30, 0, n=2, on=0.08, off=0.07)
        show_mode_color()
    elif phase == 2:
        brightness_level = (brightness_level + 1) % len(BRIGHTNESS_LEVELS)
        save_state()
        flash(20, 0, 30, n=brightness_level + 1, on=0.1, off=0.1)
        show_mode_color()
    elif phase == 3:
        factory_reset()  # does not return


def poll_button():
    global _btn_down_at, _hold_phase, _clicks, _last_release, next_at
    now = time.monotonic()
    down = not button.value

    if down and _btn_down_at is None:
        _btn_down_at = now
        _hold_phase = 0

    elif down and _btn_down_at is not None:
        elapsed = now - _btn_down_at
        if elapsed >= HOLD_RESET and _hold_phase < 3:
            _hold_phase = 3
        elif elapsed >= HOLD_BRIGHT and _hold_phase < 2:
            _hold_phase = 2
        elif elapsed >= HOLD_PAUSE and _hold_phase < 1:
            _hold_phase = 1
        if _hold_phase > 0:
            _hold_feedback(_hold_phase, elapsed)

    elif (not down) and _btn_down_at is not None:
        elapsed = now - _btn_down_at
        _btn_down_at = None
        if _hold_phase > 0:
            phase = _hold_phase
            _hold_phase = 0
            show_mode_color()
            _clicks = 0
            _exec_hold(phase)
            next_at = time.monotonic() + rand_delay() * 0.3
        elif elapsed >= 0.02:                     # debounce
            _clicks += 1
            _last_release = now

    if _clicks > 0 and (now - _last_release) > CLICK_GAP and _btn_down_at is None:
        count = _clicks
        _clicks = 0
        _exec_clicks(count)
        next_at = time.monotonic() + rand_delay() * 0.3


# ── optional STEMMA QT OLED (128x32 SSD1306) ───────────────────────────

_oled_dev = None
_oled_lines = None
_oled_last = 0.0


def try_init_oled():
    global _oled_dev, _oled_lines
    try:
        import busio
        import displayio
        import terminalio
        import adafruit_displayio_ssd1306
        from adafruit_display_text import label
    except ImportError:
        return
    try:
        try:
            displayio.release_displays()
        except Exception:
            pass
        i2c = busio.I2C(board.SCL, board.SDA)
        # CircuitPython 9 renamed I2CDisplay → I2CDisplayBus; support both.
        I2CBus = getattr(displayio, "I2CDisplayBus",
                         getattr(displayio, "I2CDisplay", None))
        bus = I2CBus(i2c, device_address=0x3C)
        dev = adafruit_displayio_ssd1306.SSD1306(bus, width=128, height=32)
        g = displayio.Group()
        title = label.Label(terminalio.FONT, text="MOUSE JIGGLER v2", x=0, y=4)
        line1 = label.Label(terminalio.FONT, text="Mode: ----", x=0, y=16)
        line2 = label.Label(terminalio.FONT, text="0 moves  0s", x=0, y=27)
        g.append(title); g.append(line1); g.append(line2)
        try:
            dev.root_group = g                # CircuitPython 9+
        except AttributeError:
            dev.show(g)                       # CircuitPython 8
        _oled_dev = dev
        _oled_lines = (line1, line2)
    except Exception:
        _oled_dev = None
        _oled_lines = None


def update_oled():
    global _oled_last
    if _oled_lines is None:
        return
    now = time.monotonic()
    if now - _oled_last < 0.5:
        return
    _oled_last = now
    status = "PAUSED" if paused else MODE_NAMES[mode]
    vis = "" if led_visible else " *"
    lvl = LEVEL_NAMES[brightness_level]
    line1, line2 = _oled_lines
    line1.text = "Mode: {}{} [{}]".format(status, vis, lvl)
    up = int(now - boot_time)
    h = up // 3600
    m = (up % 3600) // 60
    s = up % 60
    line2.text = "{} moves  {}h{:02d}m{:02d}s".format(move_count, h, m, s)


# ── boot animation ─────────────────────────────────────────────────────

def boot_animation():
    if not led_visible:
        return
    sequence = (STEALTH, NATURAL, GHOST, WIGGLE, READING, HUMAN)
    for m in sequence:
        r, g, b = BASE_COLORS[m]
        for k in range(1, 9):
            raw_pixel(int(r * k * 0.8), int(g * k * 0.8), int(b * k * 0.8))
            time.sleep(0.012)
        for k in range(8, 0, -1):
            raw_pixel(int(r * k * 0.8), int(g * k * 0.8), int(b * k * 0.8))
            time.sleep(0.012)
    raw_pixel(0, 0, 0)
    time.sleep(0.08)


# ── main loop ──────────────────────────────────────────────────────────

seed_rng()
try_init_oled()
boot_animation()
show_mode_color()
next_at = time.monotonic() + rand_delay()

while True:
    poll_button()
    now = time.monotonic()

    if paused or mode == OFF:
        if _hold_phase == 0 and _btn_down_at is None:   # don't stomp hold feedback
            idle_breathe()
        # eat scheduled movements so we don't burst immediately on resume
        if now >= next_at:
            next_at = now + rand_delay()
    elif now >= next_at:
        do_jiggle()
        next_at = now + rand_delay()

    update_oled()
    time.sleep(0.01)
