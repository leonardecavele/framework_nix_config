"""Time-based launcher motion. Retarget the current position, never queue transitions."""


def ease(t: float) -> float:
    # An inverse cubic reaches the destination gently, including on slow frames.
    return 1 - (1 - min(1.0, max(0.0, t))) ** 3


class Slide:
    def __init__(self):
        self.start = self.value = self.target = 0.0
        self.since = 0
        self.duration = 0.0

    def to(self, visible: bool, now: int):
        self.start, self.target = self.value, float(visible)
        self.since = now
        self.duration = abs(self.target - self.start) * (250000 if visible else 155000)

    def advance(self, now: int) -> bool:
        if now >= self.since + self.duration:
            self.value = self.target
            return False
        fraction = ease((now - self.since) / self.duration)
        self.value = self.start + (self.target - self.start) * fraction
        return True
