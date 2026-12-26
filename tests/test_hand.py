import unittest
from gaze_control.hand import map_tip, PointerFilter, PinchGestures


class HandTests(unittest.TestCase):
    def test_mapping_reaches_edges(self):
        self.assertEqual(map_tip((0.0, 1.0)), (0.0, 1.0))
        self.assertAlmostEqual(map_tip((0.5, 0.5))[0], 0.5)

    def test_smoothing_and_reset(self):
        f = PointerFilter()
        f.update((0.5, 0.5), 0)
        self.assertEqual(f.update((0.501, 0.5), 0.02), (0.5, 0.5))
        x, _ = f.update((0.9, 0.5), 0.04)
        self.assertTrue(0.5 < x < 0.9)
        f.reset()
        self.assertEqual(f.update((0.1, 0.2), 1), (0.1, 0.2))

    def test_click_once_and_rearm(self):
        g = PinchGestures()
        self.assertIsNone(g.update(0.1, 0.8, 0))
        g.update(0.8, 0.8, 1)
        self.assertEqual(g.update(0.2, 0.8, 2), "pinch")
        self.assertIsNone(g.update(0.3, 0.8, 2.1))
        self.assertEqual(g.update(0.5, 0.8, 2.2), "left")
        self.assertIsNone(g.update(0.5, 0.8, 2.3))

    def test_drag_and_right(self):
        g = PinchGestures()
        g.update(0.8, 0.8, 0)
        g.update(0.2, 0.8, 1)
        self.assertEqual(g.update(0.2, 0.8, 1.7), "drag")
        self.assertEqual(g.update(0.6, 0.8, 1.8), "release")
        self.assertEqual(g.update(0.8, 0.2, 2), "pinch")
        self.assertEqual(g.update(0.8, 0.6, 2.1), "right")
        g.reset()
        self.assertIsNone(g.update(0.2, 0.8, 3))


if __name__ == "__main__":
    unittest.main()
