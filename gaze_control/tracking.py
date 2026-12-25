"""Extract iris position and eye openness from MediaPipe face landmarks."""
import math


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def eye_measurement(points, corners, lids, iris):
    left, right = sorted((points[corners[0]], points[corners[1]]), key=lambda p: p[0])
    width = distance(left, right)
    if width < 1e-6:
        return None
    center = tuple(sum(points[i][axis] for i in iris) / len(iris) for axis in range(2))
    horizontal = (center[0] - left[0]) / width
    top, bottom = (points[i] for i in lids)
    # Vertical iris position is normalized by eye width to remain stable during blinks.
    vertical = (center[1] - (left[1] + right[1]) / 2) / width
    return (horizontal, vertical), distance(top, bottom) / width


class Tracker:
    def __init__(self):
        import mediapipe as mp
        self.mesh = mp.solutions.face_mesh.FaceMesh(
            max_num_faces=1, refine_landmarks=True,
            min_detection_confidence=0.6, min_tracking_confidence=0.6)

    def process(self, rgb):
        result = self.mesh.process(rgb)
        if not result.multi_face_landmarks:
            return None
        height, width = rgb.shape[:2]
        points = [(p.x * width, p.y * height) for p in result.multi_face_landmarks[0].landmark]
        a = eye_measurement(points, (33, 133), (159, 145), (468, 469, 470, 471, 472))
        b = eye_measurement(points, (362, 263), (386, 374), (473, 474, 475, 476, 477))
        if a is None or b is None:
            return None
        return tuple((a[0][i] + b[0][i]) / 2 for i in range(2)), (a[1] + b[1]) / 2

    def close(self):
        self.mesh.close()
