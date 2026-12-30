import unittest

from config_setup.sprites import PALETTE, frames


class SpriteTests(unittest.TestCase):
    def test_dimensions_and_timing(self):
        for scene in ["welcome", "peek", "success", "surprise", "sleep"]:
            sequence = list(frames(scene))
            self.assertGreater(len(set(image for image, _ in sequence)), 1)
            self.assertLess(sum(delay for _, delay in sequence), 2)
            for image, delay in sequence:
                self.assertGreaterEqual(delay, 0)
                self.assertEqual(len(image), 24)
                for row in image:
                    self.assertEqual(len(row), 32)
                    self.assertFalse(set(row) - set(PALETTE) - {"."})

    def test_toothless_smile(self):
        images = [image for image, _ in frames("success")]
        self.assertEqual(images[0], images[-1])
        self.assertIn("W", "".join(images[0]))
        grin = max(images, key=lambda image: "".join(image).count("P"))
        self.assertIn("PPPP", "".join(grin))
        self.assertNotIn("W", "".join(grin))

    def test_demo_sequence(self):
        expected = [frame for scene in ("welcome", "peek", "surprise", "success", "sleep")
                    for frame, _ in frames(scene)]
        self.assertEqual([frame for frame, _ in frames("demo")], expected)
