# boot.py — runs once at USB enumeration, before code.py
#
# Hides everything Trinkey-shaped from the host:
#   • disables the CIRCUITPY mass-storage drive
#   • disables the CDC serial console
#   • disables USB MIDI
#   • leaves only an HID mouse exposed
#
# Then spoofs the USB VID / PID / manufacturer / product strings so the device
# enumerates as an ordinary consumer mouse. Pick one of the IDENTITY lines
# below; the default is the very common Logitech B100.
#
# SAFETY HATCH: hold the button while plugging in to keep the CIRCUITPY drive
# mounted, so you can copy new code / libraries onto the device.

import board
import digitalio
import storage
import supervisor
import usb_cdc
import usb_hid

# Read the button at boot. Active-low (pull-up). If it's held down, we leave
# the drive and serial console mounted so the device is reprogrammable.
_btn = digitalio.DigitalInOut(board.BUTTON)
_btn.switch_to_input(pull=digitalio.Pull.UP)
_programming_mode = not _btn.value
_btn.deinit()

if not _programming_mode:
    storage.disable_usb_drive()
    usb_cdc.disable()

    # Some CircuitPython builds enable USB MIDI by default. Disable if present.
    try:
        import usb_midi
        usb_midi.disable()
    except (ImportError, RuntimeError):
        pass

    usb_hid.enable((usb_hid.Device.MOUSE,))

    # ── USB identity ─────────────────────────────────────────────────────
    # Pick exactly one. Default = Logitech B100 (extremely common OEM mouse).
    IDENTITY = ("Logitech",  "USB Optical Mouse",     0x046D, 0xC077)
    # IDENTITY = ("Logitech",  "Logitech Mouse M100",  0x046D, 0xC05A)
    # IDENTITY = ("Logitech",  "USB Receiver",         0x046D, 0xC52B)
    # IDENTITY = ("Microsoft", "Basic Optical Mouse",  0x045E, 0x0040)
    # IDENTITY = ("Microsoft", "Comfort Mouse 4500",   0x045E, 0x076C)
    # IDENTITY = ("Dell",      "Dell MS116 USB Mouse", 0x413C, 0x301A)
    # IDENTITY = ("HP",        "HP USB Optical Mouse", 0x03F0, 0x094A)
    # IDENTITY = ("Lenovo",    "ThinkPad USB Mouse",   0x17EF, 0x608D)
    # IDENTITY = ("Razer",     "Razer DeathAdder",     0x1532, 0x0084)

    mfr, prod, vid, pid = IDENTITY
    supervisor.set_usb_identification(
        vid=vid, pid=pid, manufacturer=mfr, product=prod,
    )
