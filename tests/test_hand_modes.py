"""Regression tests for the restored F8 hand-control mode."""
import unittest
from gaze_control.hand import map_tip, PointerFilter, PinchGestures


class HandRegressionTests(unittest.TestCase):
    def test_full_screen_reach(self):
        self.assertEqual(map_tip((0, 0)), (0, 0))
        self.assertEqual(map_tip((1, 1)), (1, 1))

    def test_filter_reset_after_loss(self):
        f = PointerFilter()
        f.update((0.8, 0.8), 0)
        f.reset()
        self.assertEqual(f.update((0.1, 0.2), 1), (0.1, 0.2))

    def test_long_pinch_releases_drag_once(self):
        g = PinchGestures()
        g.update(0.8, 0.8, 0)
        self.assertEqual(g.update(0.1, 0.8, 1), "pinch")
        self.assertEqual(g.update(0.1, 0.8, 1.7), "drag")
        self.assertIsNone(g.update(0.1, 0.8, 2))
        self.assertEqual(g.update(0.8, 0.8, 2.1), "release")

    def test_reacquisition_requires_open_fingers(self):
        g = PinchGestures()
        g.update(0.8, 0.8, 0)
        g.update(0.1, 0.8, 1)
        g.reset()
        self.assertIsNone(g.update(0.8, 0.8, 2))
        self.assertEqual(g.update(0.1, 0.8, 3), "pinch")
