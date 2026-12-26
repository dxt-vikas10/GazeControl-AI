"""Local hand tracking and pointer gestures."""
import math


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def map_tip(tip, margin=0.18):
    """Map the mirrored camera's central active area onto the whole screen."""
    return tuple(max(0.0, min(1.0, (v - margin) / (1 - 2 * margin))) for v in tip)


class PointerFilter:
    """Time-based smoothing with a small stationary dead zone."""
    def __init__(self, speed=2):
        self.speed = max(1, min(5, speed))
        self.reset()

    def reset(self):
        self.position = self.time = None

    def update(self, point, now):
        if self.position is None or now - self.time > 0.3:
            self.position, self.time = point, now
            return point
        dt = max(0.001, min(0.1, now - self.time))
        self.time = now
        delta = distance(point, self.position)
        if delta < (0.009, 0.006, 0.004, 0.003, 0.002)[self.speed-1]:
            return self.position
        # Respond faster to deliberate movement while smoothing small movements.
        cutoff = min(5.0 + self.speed, (0.8 + self.speed * 0.45) + delta * (12 + self.speed * 6))
        alpha = 1 - math.exp(-2 * math.pi * cutoff * dt)
        self.position = tuple(a + alpha * (b - a) for a, b in zip(self.position, point))
        return self.position


class PinchGestures:
    """Hysteresis prevents repeated clicks while fingers remain together."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.kind = None
        self.started = None
        self.armed = False
        self.drag = False

    def update(self, index_ratio, middle_ratio, now):
        # Return one action per transition. Require open fingers after tracking resumes.
        if not self.armed:
            if index_ratio > 0.43 and middle_ratio > 0.43:
                self.armed = True
            return None
        if self.kind is None:
            kind = "left" if index_ratio < 0.28 else "right" if middle_ratio < 0.25 else None
            if kind:
                self.kind, self.started = kind, now
                return "pinch"
            return None
        ratio = index_ratio if self.kind == "left" else middle_ratio
        if ratio > 0.43:
            kind, was_drag = self.kind, self.drag
            self.kind, self.drag = None, False
            return "release" if was_drag else kind
        if self.kind == "left" and not self.drag and now - self.started >= 0.6:
            self.drag = True
            return "drag"
        return None


class HandTracker:
    def __init__(self):
        import mediapipe as mp
        self.hands = mp.solutions.hands.Hands(
            max_num_hands=1, model_complexity=1,
            min_detection_confidence=0.6, min_tracking_confidence=0.6)

    def process(self, rgb):
        result = self.hands.process(rgb)
        if not result.multi_hand_landmarks:
            return None
        points = [(p.x, p.y) for p in result.multi_hand_landmarks[0].landmark]
        h, w = rgb.shape[:2]
        pixels = [(x * w, y * h) for x, y in points]
        scale = distance(pixels[5], pixels[17])
        if scale < 12:
            return None
        return (points[8], distance(pixels[4], pixels[8]) / scale,
                distance(pixels[4], pixels[12]) / scale, points)

    def close(self):
        self.hands.close()


def pose_command(points):
    """Recognize deliberate extended-finger poses using joint angles."""
    def extended(base, joint, tip):
        a, b, c = points[base], points[joint], points[tip]
        u, v = (a[0]-b[0], a[1]-b[1]), (c[0]-b[0], c[1]-b[1])
        length = math.hypot(*u) * math.hypot(*v)
        return length > 1e-8 and (u[0]*v[0] + u[1]*v[1]) / length < -0.72
    fingers = [extended(i, i+1, i+3) for i in (5, 9, 13, 17)]
    if all(fingers):
        return "scroll"
    if fingers == [True, True, True, False]:
        return "sensitivity"
    return None


class HoldCommand:
    """Emit once after a continuous pose; require release before another command."""
    def __init__(self, duration=0.9):
        self.duration = duration
        self.reset()

    def reset(self):
        self.pose = self.since = None
        self.fired = False

    def update(self, pose, now):
        if pose != self.pose:
            self.pose, self.since, self.fired = pose, now, False
        if pose and not self.fired and now - self.since >= self.duration:
            self.fired = True
            return pose
        return None


class TrackingGrace:
    """Freeze on missing frames and pause after a sustained loss."""
    def __init__(self, timeout=0.7):
        self.timeout = timeout
        self.missing_since = None

    def update(self, present, now):
        if present:
            self.missing_since = None
            return False
        if self.missing_since is None:
            self.missing_since = now
        return now - self.missing_since >= self.timeout

    def reset(self):
        self.missing_since = None
