"""Hardware-independent gaze mapping and gesture state."""
from dataclasses import dataclass
import json
import math
from pathlib import Path
import statistics


def clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def expand_horizontal(x, left_gain=1.8, right_gain=1.3):
    """Extend edge reach while keeping small movements near the center unchanged."""
    x = clamp(x)
    if x < 0.38:
        return clamp(0.38 - (0.38 - x) * left_gain)
    if x > 0.62:
        return clamp(0.62 + (x - 0.62) * right_gain)
    return x


class Smoother:
    def __init__(self, alpha=0.25, deadzone=0.0):
        if not 0 < alpha <= 1:
            raise ValueError("alpha must be in (0, 1]")
        if not 0 <= deadzone < 1:
            raise ValueError("deadzone must be in [0, 1)")
        self.alpha = alpha
        self.deadzone = deadzone
        self.value = None

    def reset(self):
        self.value = None

    def update(self, point):
        if self.value is None:
            self.value = tuple(point)
        elif math.dist(self.value, point) > self.deadzone:
            self.value = tuple(a + self.alpha * (b - a) for a, b in zip(self.value, point))
        return self.value


def solve3(matrix, vector):
    rows = [list(row) + [v] for row, v in zip(matrix, vector)]
    for i in range(3):
        pivot = max(range(i, 3), key=lambda j: abs(rows[j][i]))
        if abs(rows[pivot][i]) < 1e-9:
            raise ValueError("Calibration points are too similar. Try again.")
        rows[i], rows[pivot] = rows[pivot], rows[i]
        scale = rows[i][i]
        rows[i] = [v / scale for v in rows[i]]
        for j in range(3):
            if j != i:
                factor = rows[j][i]
                rows[j] = [a - factor * b for a, b in zip(rows[j], rows[i])]
    return [row[3] for row in rows]


@dataclass
class Calibration:
    x: list
    y: list
    head: dict = None

    @classmethod
    def fit(cls, samples):
        if len(samples) < 3:
            raise ValueError("At least three calibration samples are required.")
        features = [(1, gaze[0], gaze[1]) for gaze, _ in samples]
        matrix = [[sum(f[i] * f[j] for f in features) for j in range(3)] for i in range(3)]
        coefficients = []
        for axis in range(2):
            vector = [sum(f[i] * sample[1][axis] for f, sample in zip(features, samples)) for i in range(3)]
            coefficients.append(solve3(matrix, vector))
        return cls(*coefficients)

    def map(self, gaze, pose=None):
        from .enhancements import correct_head
        f = (1, *gaze)
        point = tuple(clamp(sum(a * b for a, b in zip(c, f))) for c in (self.x, self.y))
        return correct_head(point, pose, self.head)

    def save(self, path):
        path = Path(path)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps({"x": self.x, "y": self.y, "head": self.head}), encoding="utf-8")
        temp.replace(path)

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        for key in ("x", "y"):
            if not isinstance(data.get(key), list) or len(data[key]) != 3 or not all(
                isinstance(v, (int, float)) and math.isfinite(v) for v in data[key]
            ):
                raise ValueError("Invalid calibration file")
        from .enhancements import valid_head
        head = data.get("head")
        return cls(data["x"], data["y"], head if valid_head(head) else None)


class BlinkDetector:
    """Trigger once on reopening after a deliberate bilateral eye closure."""
    def __init__(self, threshold=0.18, minimum=0.35, maximum=1.5, cooldown=0.7):
        self.threshold = threshold
        self.minimum = minimum
        self.maximum = maximum
        self.cooldown = cooldown
        self.closed_at = None
        self.last_click = float("-inf")

    def reset(self):
        self.closed_at = None

    def update(self, openness, now):
        if openness < self.threshold:
            if self.closed_at is None:
                self.closed_at = now
            return False
        if self.closed_at is None:
            return False
        duration = now - self.closed_at
        self.closed_at = None
        if self.minimum <= duration <= self.maximum and now - self.last_click >= self.cooldown:
            self.last_click = now
            return True
        return False


def median_point(points):
    return tuple(statistics.median(p[i] for p in points) for i in range(2))
