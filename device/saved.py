# The three settings that survive unplugging: mode, light on or off, and brightness.
# They're the first three bytes of the chip's own memory, the same ones version 2 used.


class Saved:
    def __init__(self, memory, modes, levels):
        self._memory = memory
        self.mode = memory[0] if memory[0] < modes else 0
        self.lit = memory[1] != 0
        self.level = memory[2] if memory[2] < levels else 0

    def save(self):
        self._write(self.mode, int(self.lit), self.level)

    def forget(self):
        self.mode, self.lit, self.level = 0, True, 0
        self._write(255, 255, 255)  # what a new chip has there

    def _write(self, *values):
        for place, value in enumerate(values):
            if self._memory[place] != value:  # the memory wears out, so don't write what's already there
                self._memory[place] = value
