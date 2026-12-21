import contextlib
import io
import unittest

from main import main


class SetupTest(unittest.TestCase):
    def test_startup(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            main()
        self.assertIn("GazeControl AI is ready.", output.getvalue())


if __name__ == "__main__":
    unittest.main()
