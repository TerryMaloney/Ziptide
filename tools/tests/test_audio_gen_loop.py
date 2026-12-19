"""Pure tests for tools/audio_gen/generate_music.py helpers (needs numpy; no GPU, no model)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "audio_gen"))

try:
    import numpy as np
except ImportError:  # the fast preflight Python may not have numpy
    np = None

import generate_music as gm


class SlugTests(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(gm.slugify("Dark, Ambient drone! 76 BPM"), "dark_ambient_drone_76_bpm")
        self.assertEqual(gm.slugify("!!!"), "audio")


@unittest.skipIf(np is None, "numpy not installed")
class LoopTests(unittest.TestCase):
    def test_loop_seam_is_continuous(self):
        sr = 1000
        t = np.arange(10 * sr) / sr
        # A non-periodic signal: a naive cut would jump at the seam.
        sig = np.stack([np.sin(2 * np.pi * 3.3 * t) * (1 + t / 10)] * 2, axis=1)
        xf = 2.0
        loop = gm.make_loop(sig.copy(), sr, xf)
        self.assertEqual(loop.shape[0], sig.shape[0] - int(xf * sr))
        # Wrap-around step (last -> first) must be no bigger than a normal neighbouring step.
        wrap = np.abs(loop[0] - loop[-1]).max()
        typical = np.abs(np.diff(loop, axis=0)).max()
        self.assertLessEqual(wrap, typical * 1.01)

    def test_cli_rejects_long_duration(self):
        with self.assertRaises(SystemExit):
            gm.parse_args(["--prompt", "x", "--duration", "60"])


if __name__ == "__main__":
    unittest.main()
