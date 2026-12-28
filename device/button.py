# One button, six gestures. This file knows nothing about pins or clocks:
# it's told whether the button is down and what time it is, in milliseconds.


class Button:
    STEADY = 15  # a contact bounces a little, so it has to hold still this long before it counts

    def __init__(self, gap, holds):
        """gap: how close together taps have to be. holds: after how long each hold action is reached."""
        self._gap = gap
        self._holds = holds
        self._contact = self._down = False
        self._changed_at = self._pressed_at = self._released_at = 0
        self._taps = 0
        self.hold = 0  # the hold action you'd get by letting go now: 1, 2, 3, or 0 for none yet

    def update(self, contact, now):
        """Returns ("tap", how many), ("hold", which one), or None."""
        if contact != self._contact:
            self._contact, self._changed_at = contact, now
        elif contact != self._down and now - self._changed_at >= self.STEADY:
            self._down = contact
            if contact:
                self._pressed_at = self._changed_at
            else:
                hold, self.hold = self.hold, 0
                if hold:
                    self._taps = 0
                    return "hold", hold
                self._taps += 1
                self._released_at = self._changed_at
        if self._down:
            held = (now if contact else self._changed_at) - self._pressed_at
            self.hold = sum(1 for ms in self._holds if held >= ms)
        elif self._taps and not contact and now - self._released_at > self._gap:
            taps, self._taps = self._taps, 0
            return "tap", taps
        return None
