import tempfile
import unittest
from pathlib import Path
from gaze_control.core import BlinkDetector, Calibration, Smoother, median_point, expand_horizontal
from gaze_control.tracking import eye_measurement


class CoreTests(unittest.TestCase):
    def test_calibration(self):
        samples = [((x, y), (2*x-0.2, 3*y-0.1)) for x, y in
                   [(0, 0), (1, 0), (0, 1), (1, 1), (0.5, 0.5)]]
        calibration = Calibration.fit(samples)
        x, y = calibration.map((0.3, 0.2))
        self.assertAlmostEqual(x, 0.4)
        self.assertAlmostEqual(y, 0.5)
        self.assertEqual(calibration.map((20, 20)), (1, 1))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "calibration.json"
            calibration.save(path)
            self.assertEqual(Calibration.load(path), calibration)

    def test_degenerate_calibration(self):
        with self.assertRaises(ValueError):
            Calibration.fit([((0, 0), (0, 0))] * 5)

    def test_smoothing(self):
        s = Smoother(0.5)
        self.assertEqual(s.update((0, 0)), (0, 0))
        self.assertEqual(s.update((1, 1)), (0.5, 0.5))
        s.reset()
        self.assertEqual(s.update((1, 1)), (1, 1))
        with self.assertRaises(ValueError):
            Smoother(0)

    def test_smoothing_deadzone(self):
        s = Smoother(0.1, deadzone=0.01)
        self.assertEqual(s.update((0.5, 0.5)), (0.5, 0.5))
        self.assertEqual(s.update((0.503, 0.5)), (0.5, 0.5))
        self.assertAlmostEqual(s.update((1, 0.5))[0], 0.55)
        with self.assertRaises(ValueError):
            Smoother(deadzone=-1)

    def test_horizontal_reach(self):
        self.assertEqual(expand_horizontal(0.5), 0.5)
        self.assertLess(expand_horizontal(0.2, 2.3), expand_horizontal(0.2, 1.0))
        self.assertEqual(expand_horizontal(0.1, 3.0), 0)
        self.assertEqual(expand_horizontal(0.9, 1.0, 3.0), 1)
        self.assertAlmostEqual(expand_horizontal(0.2, 1.0, 1.0), 0.2)

    def test_blink(self):
        b = BlinkDetector()
        self.assertFalse(b.update(0.1, 0))
        self.assertFalse(b.update(0.3, 0.1))
        self.assertFalse(b.update(0.1, 1))
        self.assertTrue(b.update(0.3, 1.5))
        self.assertFalse(b.update(0.3, 1.6))
        self.assertFalse(b.update(0.1, 1.7))
        self.assertFalse(b.update(0.3, 2.1))

    def test_measurement(self):
        points = [(0, 0), (10, 0), (5, -1), (5, 1), (5, 0)]
        gaze, openness = eye_measurement(points, (0, 1), (2, 3), (4,))
        self.assertEqual(gaze, (0.5, 0))
        self.assertAlmostEqual(openness, 0.2)

    def test_median(self):
        self.assertEqual(median_point([(0, 0), (1, 1), (10, 10)]), (1, 1))


if __name__ == "__main__":
    unittest.main()
