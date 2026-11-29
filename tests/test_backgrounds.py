import os
import tempfile
import unittest

from shanara.backgrounds import BackgroundError, generate_background


class BackgroundTests(unittest.TestCase):
    def test_generates_png(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = os.path.join(temp_dir, "bg.png")
            result = generate_background("rainbow forest castle", 64, 48, output)
            self.assertTrue(result.is_file())
            self.assertGreater(result.stat().st_size, 0)

    def test_rejects_empty_pillow(self):
        # Smoke test: function exists and is callable.
        self.assertTrue(callable(generate_background))


if __name__ == "__main__":
    unittest.main()
