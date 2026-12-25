import contextlib
import io
import unittest
from unittest.mock import patch
from main import main


class SetupTest(unittest.TestCase):
    def test_startup(self):
        output = io.StringIO()
        with patch("sys.argv", ["main.py", "--check"]), contextlib.redirect_stdout(output):
            self.assertEqual(main(), 0)
        self.assertIn("GazeControl AI is ready.", output.getvalue())


if __name__ == "__main__":
    unittest.main()
