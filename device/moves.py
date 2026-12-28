# How the pointer moves in each mode.
#
# Each function yields small steps: right, down, wheel, and the milliseconds until the next step.
# The caller plays them one at a time and looks at the button in between, so a tap is never missed.
#   r     the random module
#   away  how far the pointer is from where it started, [right, down], always up to date

import math

from config import LEASH


def bell(r, spread):
    """A random number around zero: usually small, sometimes bigger (a normal distribution with this spread)."""
    return (sum(r.random() for _ in range(6)) - 3) * 1.4142 * spread


def limit(value, most):
    return max(-most, min(most, value))


def leash(step, away):
    """Turns a step around that would lead even farther away than the leash allows."""
    return -step if abs(away) > LEASH and step * away > 0 else step


def stealth(r, away):
    """One nudge of 1 to 3 pixels in any direction."""
    angle = r.random() * 2 * math.pi
    far = 1 + r.random() * 2
    right, down = round(math.cos(angle) * far), round(math.sin(angle) * far)
    yield leash(right, away[0]), leash(down, away[1]), 0, 0


def natural(r, away):
    """A hand resting on the mouse: a short burst that leans one way, sometimes with an afterthought."""
    lean_right, lean_down = bell(r, 1.1), bell(r, 1.1)
    steps = r.randint(4, 16)
    for n in range(steps):
        wait = 8 + r.random() * 40
        if n == 0 or n == steps - 1:
            wait += r.random() * 30
        right = int(limit(lean_right + bell(r, 1.4), 6))
        down = int(limit(lean_down + bell(r, 1.4), 6))
        yield leash(right, away[0]), leash(down, away[1]), 0, wait
    if r.random() < 0.3:
        yield 0, 0, 0, 50 + r.random() * 150
        for _ in range(r.randint(2, 6)):
            yield leash(r.randint(-4, 4), away[0]), leash(r.randint(-4, 4), away[1]), 0, 10 + r.random() * 30


def ghost(r, away):
    """Out, a short stop, and back to exactly the same pixel."""
    right = down = 0
    for _ in range(r.randint(6, 18)):
        x, y = r.randint(-4, 4), r.randint(-4, 4)
        right += x
        down += y
        yield x, y, 0, 8 + r.random() * 35
    yield 0, 0, 0, 40 + r.random() * 200
    for left in range(r.randint(6, 18), 0, -1):
        if left > 1:
            x, y = round(bell(r, 0.35) - right / left), round(bell(r, 0.35) - down / left)
        else:
            x, y = -right, -down
        right += x
        down += y
        yield x, y, 0, 8 + r.random() * 35


def wiggle(r, away):
    """A quick back and forth that you can see. Good for testing."""
    far = r.randint(6, 12)
    right, down = r.choice(((far, 0), (0, far)))
    for _ in range(r.randint(2, 4)):
        yield right, down, 0, 50 + r.random() * 30
        yield -right, -down, 0, 50 + r.random() * 30


def reading(r, away):
    """A few ticks of the scroll wheel, with a little drift."""
    wheel = r.choice((-1, 1))
    for _ in range(r.randint(2, 5)):
        yield 0, 0, wheel, 150 + r.random() * 350
        if r.random() < 0.4:
            yield leash(r.randint(-2, 2), away[0]), leash(r.randint(-2, 2), away[1]), 0, 50 + r.random() * 100


def human(r, away):
    """A mix of all the others, mostly the small ones."""
    dice = r.random()
    if dice < 0.40:
        move = stealth
    elif dice < 0.70:
        move = natural
    elif dice < 0.85:
        move = ghost
    elif dice < 0.95:
        move = reading
    else:
        move = wiggle
    return move(r, away)


MOVES = {
    "STEALTH": stealth,
    "NATURAL": natural,
    "GHOST": ghost,
    "WIGGLE": wiggle,
    "READING": reading,
    "HUMAN": human,
}
