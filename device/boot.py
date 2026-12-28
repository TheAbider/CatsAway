# Runs once, right after plugging in and before the computer gets to see the stick.
#
# The light turns white for a moment. Press the button then, and the CIRCUITPY drive stays on so you can change files.
# Otherwise the stick shows up as a mouse and nothing else.
#
# (Don't hold the button WHILE plugging in: that starts the chip's own loader, and nothing in here runs.)

import time

import board
import digitalio
import neopixel_write
import storage
import supervisor
import usb_cdc
import usb_hid

import config

# Before anything is hidden: with a mistake in config.py, the rest is skipped and the drive stays on.
maker, product, vendor_id, product_id = config.IDENTITY

button = digitalio.DigitalInOut(board.BUTTON)
button.switch_to_input(pull=digitalio.Pull.UP)
pixel = digitalio.DigitalInOut(board.NEOPIXEL)
pixel.switch_to_output()
if hasattr(board, "NEOPIXEL_POWER"):  # the QT Py's light has a switch of its own
    power = digitalio.DigitalInOut(board.NEOPIXEL_POWER)
    power.switch_to_output(True)


def show(red, green, blue):
    neopixel_write.neopixel_write(pixel, bytes((green, red, blue)))


def pressed(seconds):
    """Waits this long for the button."""
    end = time.monotonic_ns() + int(seconds * 1000) * 1000000
    while time.monotonic_ns() < end:
        if not button.value:
            return True
        time.sleep(0.01)
    return False


show(20, 20, 20)
if pressed(config.EDIT_WINDOW):
    show(0, 40, 0)
    time.sleep(0.5)
else:
    storage.disable_usb_drive()
    usb_cdc.disable()
    try:
        import usb_midi

        usb_midi.disable()
    except ImportError:  # not every board has it
        pass
    usb_hid.enable((usb_hid.Device.MOUSE,))
    supervisor.set_usb_identification(manufacturer=maker, product=product, vid=vendor_id, pid=product_id)
show(0, 0, 0)
