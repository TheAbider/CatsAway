# CatsAway settings. Everything you might want to change is in this file.

# What the computer sees when you plug the stick in: maker, product, vendor ID, product ID.
# Keep exactly one of these lines active.
IDENTITY = ("Logitech", "USB Optical Mouse", 0x046D, 0xC077)  # Logitech B100
# IDENTITY = ("Logitech", "Logitech Mouse M100", 0x046D, 0xC05A)
# IDENTITY = ("Logitech", "USB Receiver", 0x046D, 0xC52B)
# IDENTITY = ("Microsoft", "Basic Optical Mouse", 0x045E, 0x0040)
# IDENTITY = ("Microsoft", "Comfort Mouse 4500", 0x045E, 0x076C)
# IDENTITY = ("Dell", "Dell MS116 USB Mouse", 0x413C, 0x301A)
# IDENTITY = ("HP", "HP USB Optical Mouse", 0x03F0, 0x094A)
# IDENTITY = ("Lenovo", "ThinkPad USB Mouse", 0x17EF, 0x608D)
# IDENTITY = ("Razer", "Razer DeathAdder", 0x1532, 0x0084)

# After plugging in, the light is white for this many seconds.
# Press the button in that time and the CIRCUITPY drive stays on, so you can change files.
EDIT_WINDOW = 1.5

# The modes, in the order you tap through them:
# name, light at LOW brightness (red, green, blue), shortest and longest break between two moves in seconds.
# How each one moves is in moves.py, under the same name.
MODES = (
    ("STEALTH", (0, 4, 0), 30, 120),
    ("NATURAL", (0, 0, 5), 5, 30),
    ("GHOST", (3, 0, 4), 10, 45),
    ("WIGGLE", (0, 4, 4), 2, 5),
    ("READING", (4, 3, 0), 8, 20),
    ("HUMAN", (3, 3, 3), 8, 40),
    ("OFF", (0, 0, 0), 0, 0),
)

# Now and then a break lasts two to five times as long, like someone who stepped away. 0.07 means 7 breaks in 100.
LONG_BREAK = 0.07

# The pointer never wanders farther than about this many pixels from where you left it.
LEASH = 60

# The brightness levels: name, and how much brighter than the colors above.
BRIGHTNESS = (("LOW", 1), ("MED", 2.5), ("HIGH", 5))

# The button, in milliseconds. Taps closer together than TAP_GAP belong to one gesture.
TAP_GAP = 400
HOLD_PAUSE = 1000
HOLD_BRIGHTNESS = 3000
HOLD_RESET = 6000
