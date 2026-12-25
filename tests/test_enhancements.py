import tempfile
import unittest
from pathlib import Path
from gaze_control.core import Calibration
from gaze_control.enhancements import (Preferences, calibration_error, correct_head,
                                       fit_head, valid_head)


class EnhancementTests(unittest.TestCase):
    def test_quality(self):
        samples = [((x, y), (x, y)) for x, y in
                   [(0.1, 0.1), (0.5, 0.1), (0.9, 0.1), (0.9, 0.5),
                    (0.9, 0.9), (0.5, 0.9), (0.1, 0.9), (0.1, 0.5), (0.5, 0.5)]]
        self.assertLess(calibration_error(samples, Calibration.fit), 1e-6)

    def test_head_correction_and_roundtrip(self):
        samples = [((0, 0), (0.5, 0.5)), ((10, 0), (0.6, 0.5)),
                   ((-10, 0), (0.4, 0.5)), ((0, 10), (0.5, 0.6)),
                   ((0, -10), (0.5, 0.4))]
        head = fit_head(samples)
        self.assertTrue(valid_head(head))
        corrected = correct_head((0.6, 0.5), (10, 0), head)
        self.assertLess(abs(corrected[0] - 0.5), 0.02)
        self.assertEqual(correct_head((0.6, 0.5), (90, 0), head), (0.6, 0.5))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "calibration.json"
            model = Calibration([0, 1, 0], [0, 0, 1], head)
            model.save(p)
            self.assertEqual(Calibration.load(p), model)
        with self.assertRaises(ValueError):
            fit_head([((0, 0), (0.5, 0.5))] * 5)

    def test_preferences(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            self.assertEqual(Preferences.load(p), Preferences())
            settings = Preferences(1, 4, 2, 3)
            settings.save(p)
            self.assertEqual(Preferences.load(p), settings)
            p.write_text('{"speed": 99, "left": "bad", "gesture": -1}')
            self.assertEqual(Preferences.load(p), Preferences())
