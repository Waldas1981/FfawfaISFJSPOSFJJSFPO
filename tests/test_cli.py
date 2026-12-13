import os
import tempfile
import unittest

from lesslag.cli import main
from lesslag.demo import build_demo_world


class TestCLI(unittest.TestCase):
    def test_no_args_prints_help_returns_2(self):
        self.assertEqual(main([]), 2)

    def test_missing_world_returns_2_no_traceback(self):
        self.assertEqual(main(["/no/such/world"]), 2)

    def test_scan_demo_world(self):
        with tempfile.TemporaryDirectory() as d:
            world = build_demo_world(os.path.join(d, "world"))
            out = os.path.join(d, "out.html")
            code = main([world, "-o", out, "--json", os.path.join(d, "o.json"),
                         "--png", os.path.join(d, "o.png")])
            self.assertEqual(code, 0)
            self.assertTrue(os.path.isfile(out))
            self.assertTrue(os.path.isfile(os.path.join(d, "o.json")))
            self.assertTrue(os.path.isfile(os.path.join(d, "o.png")))

    def test_demo_command(self):
        with tempfile.TemporaryDirectory() as d:
            cwd = os.getcwd()
            os.chdir(d)
            try:
                code = main(["demo", "-o", "demo.html"])
                self.assertEqual(code, 0)
                self.assertTrue(os.path.isfile("demo.html"))
                self.assertTrue(os.path.isdir("lesslag-demo-world"))
            finally:
                os.chdir(cwd)


if __name__ == "__main__":
    unittest.main()
