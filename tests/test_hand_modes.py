import unittest
from gaze_control.hand import HoldCommand, TrackingGrace, PointerFilter, pose_command


def hand_pose(extended):
    points = [(0., 0.)] * 21
    for n, base in enumerate((5, 9, 13, 17)):
        x = n * 0.2
        points[base] = (x, 0.5)
        points[base+1] = (x, 0.4)
        points[base+3] = (x, 0.2 if extended[n] else 0.48)
    return points


class HandModeTests(unittest.TestCase):
    def test_poses(self):
        self.assertEqual(pose_command(hand_pose([1, 1, 1, 1])), "scroll")
        self.assertEqual(pose_command(hand_pose([1, 1, 1, 0])), "sensitivity")
        self.assertIsNone(pose_command(hand_pose([1, 0, 0, 0])))

    def test_hold_requires_release(self):
        c = HoldCommand()
        self.assertIsNone(c.update("scroll", 0))
        self.assertIsNone(c.update(None, 0.5))
        self.assertIsNone(c.update("scroll", 1))
        self.assertEqual(c.update("scroll", 2), "scroll")
        self.assertIsNone(c.update("scroll", 3))
        c.update(None, 4)
        c.update("scroll", 5)
        self.assertEqual(c.update("scroll", 6), "scroll")

    def test_tracking_grace(self):
        g = TrackingGrace()
        self.assertFalse(g.update(False, 0))
        self.assertFalse(g.update(False, 0.3))
        self.assertFalse(g.update(True, 0.4))
        self.assertFalse(g.update(False, 1))
        self.assertTrue(g.update(False, 1.8))

    def test_speed_changes_filter(self):
        slow, fast = PointerFilter(1), PointerFilter(5)
        for f in (slow, fast):
            f.update((0.2, 0.2), 0)
        self.assertLess(slow.update((0.8, 0.8), 0.03)[0],
                        fast.update((0.8, 0.8), 0.03)[0])
