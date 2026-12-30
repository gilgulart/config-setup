import unittest

from config_setup import cat_art, themes, ui


class CatArtTests(unittest.TestCase):
    def test_portraits_dimensions_and_eyes(self):
        for key in themes.catalog():
            theme = themes.palette(key)
            pal = cat_art.palette(theme)
            for name in cat_art.PORTRAITS:
                lines = cat_art.render_portrait(theme, name, cols=34, bg=None)
                self.assertEqual(len(lines), 11)
                self.assertTrue(all(ui.width(row) == 34 for row in lines))
                self.assertTrue(all(row.endswith("\033[0m") for row in lines))
            companions = "".join(cat_art.render_portrait(theme, "companions", cols=34, bg=None))
            self.assertIn(ui.rgb(pal["B"]), companions)
            self.assertIn(ui.rgb(pal["G"]), companions)
            # Modo transparente não pinta caixas opacas com background sobre o terminal.
            self.assertNotIn("48;2;" + ui.rgb(theme["background"]), companions)

    def test_compact_portrait_opaque_preview(self):
        for key in ("mata-noturna", "minimalista-claro"):
            theme = themes.palette(key)
            lines = cat_art.render_portrait(theme, compact=True, bg=theme["background"])
            self.assertEqual(len(lines), 7)
            self.assertTrue(all(ui.width(row) == 24 for row in lines))
            self.assertIn("48;2;" + ui.rgb(theme["background"]), "".join(lines))

    def test_mirror_preserves_shape(self):
        for frame in cat_art.SNOW_WALK:
            flipped = cat_art.mirror(frame)
            self.assertEqual(len(flipped), len(frame))
            self.assertEqual(cat_art.mirror(flipped), frame)
