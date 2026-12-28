# CatsAway: a mouse jiggler on a USB stick.
#
# Settings are in config.py, and CHEATSHEET.md explains the button.
# This file only connects the parts to the hardware.

import random
import time

import board
import digitalio
import microcontroller
import neopixel_write
import supervisor
import usb_cdc
import usb_hid

import config
import screen
from jiggler import Jiggler
from light import Light
from mouse import Mouse
from saved import Saved

# With the drive hidden, nobody would ever see an error message. So start over instead of stopping.
if usb_cdc.console is None:
    supervisor.set_next_code_file("code.py", reload_on_error=True)


def clock():
    """Milliseconds, as a whole number. time.monotonic() gets coarser the longer the stick is plugged in."""
    return time.monotonic_ns() // 1000000


def put(color):
    red, green, blue = color
    neopixel_write.neopixel_write(pixel, bytes((green, red, blue)))


button = digitalio.DigitalInOut(board.BUTTON)
button.switch_to_input(pull=digitalio.Pull.UP)
pixel = digitalio.DigitalInOut(board.NEOPIXEL)
pixel.switch_to_output()
if hasattr(board, "NEOPIXEL_POWER"):  # the QT Py's light has a switch of its own
    power = digitalio.DigitalInOut(board.NEOPIXEL_POWER)
    power.switch_to_output(True)

started = clock()
saved = Saved(microcontroller.nvm, len(config.MODES), len(config.BRIGHTNESS))
cat = Jiggler(Mouse(usb_hid.devices).move, Light(put), saved, random, started)
display = screen.find()

while True:
    now = clock()
    cat.step(not button.value, supervisor.runtime.usb_connected, now)
    if display:
        display.update(cat, started, now)
    time.sleep(0.005)
