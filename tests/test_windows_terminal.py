import json
import tempfile
import unittest
from pathlib import Path

from config_setup import files, windows_terminal

THEME = dict(
    id="mata", name="Mata", background="#0D1117", surface="#161B22", text="#E6EDF3",
    muted="#8B949E", accent="#4ADE96", info="#56D4DD", git="#C4A7E7", warning="#FBBF24",
    error="#F87171", light=False, font="JetBrainsMono Nerd Font", size=15,
    acrylic=True, opacity=78, ligatures=True,
)


class TerminalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.path = (
            self.home
            / "AppData/Local/Packages/Microsoft.WindowsTerminal_8wekyb3d8bbwe"
            / "LocalState/settings.json"
        )
        self.path.parent.mkdir(parents=True)
        self.rows = [
            {"name": "Windows PowerShell", "font": {"weight": "bold", "features": {"ss01": 1}}},
            {"name": "PS", "source": "Windows.Terminal.PowershellCore"},
            {"name": "Ubuntu", "commandline": "wsl.exe -d Ubuntu-24.04"},
            {"name": "Ubuntu-24.04", "source": "Microsoft.WSL"},
            {"name": "Ubuntu-22.04", "source": "Windows.Terminal.Wsl"},
            {"name": "PowerShell", "commandline": "cmd.exe"},
        ]
        self.data = {"profiles": {"defaults": {"opacity": 55}, "list": self.rows},
                     "schemes": [{"name": "Local"}]}
        self.path.write_text(json.dumps(self.data))

    def preview(self, distro=None, theme=THEME):
        [change], _ = windows_terminal.changes(self.home, theme, distro)
        return change

    def test_native_preview_and_apply_twice(self):
        change = self.preview()
        self.assertTrue(change.conflict)
        self.assertEqual(json.loads(self.path.read_bytes()), self.data)
        result = json.loads(change.content)
        self.assertEqual(result["profiles"]["defaults"], {"opacity": 55})
        self.assertIn({"name": "Local"}, result["schemes"])
        rows = result["profiles"]["list"]
        self.assertEqual(rows[2:], self.rows[2:])
        for profile in rows[:2]:
            scheme = next(s for s in result["schemes"] if s["name"] == profile["colorScheme"])
            self.assertEqual(scheme["background"], THEME["background"])
            self.assertEqual(profile["font"]["face"], THEME["font"])
            self.assertEqual(profile["opacity"], 78)
        self.assertEqual(rows[0]["font"]["weight"], "bold")
        self.assertEqual(rows[0]["font"]["features"]["ss01"], 1)
        files.apply(self.home, [change], approved=[change.path])
        self.assertFalse(self.preview().changed)

    def test_hybrid_matches_real_distribution_and_alias(self):
        change = self.preview("ubuntu-24.04", dict(THEME, font=None))
        rows = json.loads(change.content)["profiles"]["list"]
        for index, row in enumerate(rows):
            if index in (2, 3):
                self.assertIn("colorScheme", row)
                self.assertNotIn("face", row["font"])
            else:
                self.assertEqual(row, self.rows[index])
        self.assertFalse(windows_terminal.changes(self.home, THEME, "Ubuntu")[0])

    def test_jsonc_preserves_comments_bom_and_urls(self):
        original = (
            b'\xef\xbb\xbf{ // note\r\n"profiles":[{"name":"PowerShell", '
            b'"opacity":/*x*/99,},],"url":"https://a/*b*/",}'
        )
        self.path.write_bytes(original)
        change = self.preview()
        for fragment in (b"\xef\xbb\xbf", b"// note\r\n", b"/*x*/78", b"https://a/*b*/"):
            self.assertIn(fragment, change.content)
        self.path.write_bytes(change.content)
        self.assertFalse(self.preview().changed)

    def test_missing_and_invalid_settings(self):
        for invalid in ('{"profiles":[],"profiles":[]}', '{"profiles":{}', '{"profiles":42}'):
            self.path.write_text(invalid)
            with self.assertRaises(ValueError):
                self.preview()
        self.path.unlink()
        changes, notes = windows_terminal.changes(self.home, THEME)
        self.assertFalse(changes)
        self.assertTrue(notes)

    def test_existing_light_dark_and_custom_scheme_collision(self):
        self.rows[0]["colorScheme"] = {"dark": "Night", "light": "Day"}
        self.path.write_text(json.dumps(self.data).replace('"Night"', '/* note */"Night"'))
        change = self.preview()
        self.assertIn(b"/* note */", change.content)
        result = json.loads(change.content.replace(b"/* note */", b""))
        rows = result["profiles"]["list"]
        name = rows[1]["colorScheme"]
        self.assertEqual(rows[0]["colorScheme"], {"dark": name, "light": name})
        self.data["schemes"].append({"name": name, "background": "#FFFFFF"})
        self.path.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "conflito"):
            self.preview()
