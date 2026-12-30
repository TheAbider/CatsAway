"""A simulated stick. It runs the real files from device/, with stand-ins for CircuitPython's own modules.

The clock only moves when the program sleeps, so an hour on the stick takes a moment here. Everything that would
happen on real hardware is written down: every mouse report, every color of the light, everything hidden from the
computer. Works in Python and in MicroPython, the language CircuitPython is built on."""

import sys

HERE = __file__.replace("\\", "/").rsplit("/", 1)[0] if "/" in __file__.replace("\\", "/") else "."
DEVICE = HERE + "/../device"
OURS = ("boot", "button", "code", "config", "jiggler", "light", "mouse", "moves", "saved", "screen")
SECOND = 1000  # everything here is in milliseconds


class Unplugged(BaseException):
    pass


class Module:
    """Stands in for one of CircuitPython's modules: exactly these names, anything else is an error."""

    def __init__(self, **names):
        for name in names:
            setattr(self, name, names[name])


class Memory:
    def __init__(self, values):
        self.values = list(values)
        self.writes = 0

    def __getitem__(self, place):
        return self.values[place]

    def __setitem__(self, place, value):
        assert 0 <= value <= 255
        self.values[place] = value
        self.writes += 1


class Stick:
    def __init__(self, random, memory=(255, 255, 255), light_switch=False, display=False, uptime=0, stretch=1, config=None):
        """light_switch: like the QT Py, whose light has a power pin. display: is one plugged in?
        uptime: how long the clock has been running. stretch: makes every pause longer, to get through a day quickly.
        config: settings to change before anything runs."""
        self.random = random
        self.memory = Memory(memory)
        self.light_switch, self.display, self.stretch = light_switch, display, stretch
        self.config = config or {}
        self.ns = self.zero = uptime * 1000000
        self.end = None
        self.pressed = []  # when the button is down: [(from, to)]
        self.asleep = []  # when the computer is asleep or restarting
        self.jammed = []  # when it's there, but doesn't take reports
        self.faults = []  # when the program runs into an error it can't expect
        self.reports = []  # [(when, right, down, wheel)]
        self.lights = []  # [(when, (red, green, blue))]
        self.lines = None  # what the display shows
        self.hidden = []
        self.identity = None
        self.offered = ("keyboard", "mouse", "consumer control")
        self.woken = 0  # how often a sleeping computer was disturbed
        self.boot_error = self.error = None
        self.restarts = 0
        self._restart = False

    @property
    def now(self):
        return (self.ns - self.zero) // 1000000

    def _in(self, spans):
        return any(a <= self.now < b for a, b in spans)

    def press(self, *spans):
        """Each span is (when, how long)."""
        self.pressed += [(when, when + long) for when, long in spans]
        return self

    # The stand-ins

    def _sleep(self, seconds):
        self.ns += int(seconds * 1000000 * self.stretch + 0.5) * 1000
        if self.end is not None and self.now >= self.end:
            raise Unplugged

    def _modules(self):
        stick = self
        taken = []
        power = [not self.light_switch]

        class DigitalInOut:
            def __init__(self, pin):
                if pin in taken:
                    raise ValueError("pin in use")
                taken.append(pin)
                self.pin = pin
                self._out = None

            def switch_to_input(self, pull=None):
                assert self.pin != "BUTTON" or pull == "UP"

            def switch_to_output(self, value=False):
                self._out = value
                if self.pin == "NEOPIXEL_POWER":
                    power[0] = value

            @property
            def value(self):
                assert self.pin == "BUTTON"
                return not stick._in(stick.pressed)

        class Device:
            def __init__(self, name, page, usage):
                self.name, self.usage_page, self.usage = name, page, usage

            def send_report(self, report):
                assert self.name == "mouse" and len(report) == 4 and report[0] == 0, "not a plain mouse move"
                if stick._in(stick.asleep):
                    stick.woken += 1
                if stick._in(stick.asleep) or stick._in(stick.jammed):
                    stick._sleep(2)
                    raise OSError("USB busy")
                stick.reports.append((stick.now,) + tuple(part - 256 if part > 127 else part for part in report[1:]))

        devices = [Device("keyboard", 1, 6), Device("mouse", 1, 2), Device("consumer control", 12, 1)]

        class Kind:
            KEYBOARD, MOUSE, CONSUMER_CONTROL = devices

        def write(pixel, colors):
            assert pixel.pin == "NEOPIXEL" and len(colors) == 3
            if stick.faults and stick.now >= stick.faults[0]:
                stick.faults.pop(0)
                raise RuntimeError("something nobody thought of")
            if power[0]:
                stick.lights.append((stick.now, (colors[1], colors[0], colors[2])))

        def enable(chosen):
            stick.offered = tuple(d.name for d in chosen)

        def identify(manufacturer=None, product=None, vid=-1, pid=-1):
            stick.identity = (manufacturer, product, vid, pid)

        def next_file(name, reload_on_error=False):
            assert name == "code.py"
            stick._restart = reload_on_error

        class Runtime:
            @property
            def usb_connected(self):
                return not stick._in(stick.asleep)

        def hide(what):
            return lambda: stick.hidden.append(what)

        r = self.random
        pins = {"BUTTON": "BUTTON", "NEOPIXEL": "NEOPIXEL", "STEMMA_I2C": self._i2c}
        if self.light_switch:
            pins["NEOPIXEL_POWER"] = "NEOPIXEL_POWER"
        out = {
            "time": Module(monotonic_ns=lambda: self.ns, sleep=self._sleep),  # no monotonic(): see code.py
            "random": Module(random=r.random, randint=r.randint, choice=r.choice),  # no seed(): the chip has real chance
            "board": Module(**pins),
            "digitalio": Module(DigitalInOut=DigitalInOut, Pull=Module(UP="UP", DOWN="DOWN")),
            "neopixel_write": Module(neopixel_write=write),
            "microcontroller": Module(nvm=self.memory),
            "storage": Module(disable_usb_drive=hide("drive")),
            "usb_cdc": Module(disable=hide("serial"), console=None if "serial" in self.hidden else "a console"),
            "usb_midi": Module(disable=hide("midi")),
            "usb_hid": Module(Device=Kind, enable=enable, devices=tuple(d for d in devices if d.name in self.offered)),
            "supervisor": Module(runtime=Runtime(), set_usb_identification=identify, set_next_code_file=next_file),
        }
        out.update(self._display_modules())
        return out

    def _i2c(self):
        if not self.display:
            raise RuntimeError("No pull up found on SDA or SCL; check your wiring")
        return "the port"

    def _display_modules(self):
        if not self.display:
            return {}
        stick = self

        class Label:
            def __init__(self, font, text="", x=0, y=0):
                self.text = text

        class Display:
            def __init__(self, bus, width, height):
                assert bus == ("the port", 0x3C) and (width, height) == (128, 32)

            def __setattr__(self, name, value):
                assert name == "root_group"
                stick.lines = value

        return {
            "displayio": Module(release_displays=lambda: None, Group=list),
            "i2cdisplaybus": Module(I2CDisplayBus=lambda port, device_address: (port, device_address)),
            "terminalio": Module(FONT="a font"),
            "adafruit_displayio_ssd1306": Module(SSD1306=Display),
            "adafruit_display_text": Module(label=Module(Label=Label)),
        }

    # Running it

    def _run(self, name):
        """One of our files, the way CircuitPython runs it: fresh, with the modules it would find there."""
        for ours in OURS:
            sys.modules.pop(ours, None)
        theirs = self._modules()
        before = {n: sys.modules.get(n) for n in theirs}
        sys.path.insert(0, DEVICE)
        try:
            for n in theirs:
                sys.modules[n] = theirs[n]
            if self.config:
                import config

                for key in self.config:
                    setattr(config, key, self.config[key])
            with open(DEVICE + "/" + name) as f:
                text = f.read()
            exec(compile(text, name, "exec"), {"__name__": "__main__"})
        finally:
            sys.path.pop(0)
            for n in before:
                if before[n] is None:
                    sys.modules.pop(n, None)
                else:
                    sys.modules[n] = before[n]
            for ours in OURS:
                sys.modules.pop(ours, None)

    def crash(self, reason):
        """The chip crashed, and CircuitPython runs safemode.py instead of everything else. Returns True if that starts over."""

        class Reset(Exception):
            pass

        def reset():
            raise Reset

        reasons = Module(USER="USER", HARD_FAULT="HARD_FAULT", BROWNOUT="BROWNOUT")
        theirs = self._modules
        self._modules = lambda: {
            "time": Module(sleep=self._sleep),
            "microcontroller": Module(reset=reset),
            "supervisor": Module(runtime=Module(safe_mode_reason=reason), SafeModeReason=reasons),
        }
        self.end = None
        try:
            self._run("safemode.py")
        except Reset:
            return True
        finally:
            self._modules = theirs
        return False

    def plug_in(self, seconds):
        """Boots and runs for this long, then gets pulled out. Afterwards everything it did is in the lists above."""
        self.hidden, self.identity, self.offered = [], None, ("keyboard", "mouse", "consumer control")
        self.end = self.now + int(seconds * SECOND)
        try:
            try:
                self._run("boot.py")
            except Exception as problem:  # CircuitPython notes it down and carries on
                self.boot_error = problem
            while True:
                self._restart = False
                try:
                    self._run("code.py")
                except Exception as problem:
                    self.error = problem
                if not self._restart:
                    break
                self.restarts += 1
                self._sleep(0.5)
        except Unplugged:
            pass
        return self
