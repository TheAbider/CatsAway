# The mouse the computer sees. It needs no library: one report is four bytes (buttons, right, down, wheel).


class Mouse:
    def __init__(self, devices):
        self._device = next(d for d in devices if d.usage_page == 0x01 and d.usage == 0x02)

    def move(self, right, down, wheel=0):
        while right or down or wheel:
            step = [max(-127, min(127, part)) for part in (right, down, wheel)]
            self._device.send_report(bytes([0] + [part & 0xFF for part in step]))
            right, down, wheel = right - step[0], down - step[1], wheel - step[2]
