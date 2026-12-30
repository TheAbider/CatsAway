# Runs instead of everything else when the chip itself crashed: CircuitPython then stops in "safe mode".
# Nobody would know why the pointer stands still, so start over.
#
# Unless somebody pressed the button while the light was blinking yellow: they want the CIRCUITPY drive.

import time

import microcontroller
import supervisor

if supervisor.runtime.safe_mode_reason != supervisor.SafeModeReason.USER:
    time.sleep(1)
    microcontroller.reset()
