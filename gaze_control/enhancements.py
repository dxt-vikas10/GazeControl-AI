"""Calibration quality, optional head compensation and persisted preferences."""
from dataclasses import dataclass
import json
import math
from pathlib import Path


def calibration_error(samples, fit):
    """Leave-one-out screen error, in normalized screen coordinates."""
    errors = []
    for i, (gaze, target) in enumerate(samples):
        model = fit(samples[:i] + samples[i + 1:])
        predicted = model.map(gaze)
        errors.append(sum((a - b) ** 2 for a, b in zip(predicted, target)))
    return math.sqrt(sum(errors) / len(errors))


def fit_head(samples):
    """Fit bounded screen corrections from head angles while looking at center.

    Samples contain (pitch/yaw, uncorrected screen point). The first is neutral.
    """
    if len(samples) < 5:
        raise ValueError("Five head samples are needed.")
    ref, origin = samples[0]
    rows = [(p[0] - ref[0], p[1] - ref[1]) for p, _ in samples[1:]]
    if max(abs(x) for row in rows for x in row) < 4:
        raise ValueError("Turn your head a little farther during head calibration.")
    # Ridge regularization limits amplification of noisy or correlated angles.
    a = sum(x*x for x, y in rows) + 8
    b = sum(x*y for x, y in rows)
    d = sum(y*y for x, y in rows) + 8
    det = a*d - b*b
    weights = []
    for axis in range(2):
        u = sum(row[0] * (origin[axis] - sample[1][axis])
                for row, sample in zip(rows, samples[1:]))
        v = sum(row[1] * (origin[axis] - sample[1][axis])
                for row, sample in zip(rows, samples[1:]))
        weights.append([(d*u-b*v)/det, (a*v-b*u)/det])
    return {"reference": list(ref), "weights": weights}


def correct_head(point, pose, model):
    if pose is None or not model:
        return point
    delta = [pose[i] - model["reference"][i] for i in range(2)]
    if max(map(abs, delta)) > 35:
        return point
    return tuple(max(0, min(1, p + max(-0.3, min(0.3, sum(w*d for w, d in zip(row, delta))))))
                 for p, row in zip(point, model["weights"]))


def valid_head(value):
    try:
        return (len(value["reference"]) == 2 and len(value["weights"]) == 2
                and all(len(row) == 2 for row in value["weights"])
                and all(isinstance(v, (float, int)) and math.isfinite(v)
                        for v in [*value["reference"], *value["weights"][0], *value["weights"][1]]))
    except (KeyError, TypeError, IndexError):
        return False


@dataclass
class Preferences:
    speed: int = 2
    left: int = 2
    right: int = 1
    gesture: int = 0

    @classmethod
    def load(cls, path):
        try:
            data = json.loads(Path(path).read_text(encoding="utf8"))
            bounds = {"speed": 5, "left": 4, "right": 4, "gesture": 3}
            clean = {k: v for k, limit in bounds.items()
                     if type(v := data.get(k)) is int and 0 <= v <= limit}
            if clean.get("speed") == 0:
                clean.pop("speed")
            return cls(**clean)
        except (OSError, ValueError, TypeError, AttributeError):
            return cls()

    def save(self, path):
        path = Path(path)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(vars(self)), encoding="utf8")
        temp.replace(path)
