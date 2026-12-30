import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config_setup import updates as u


class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_offline_latest(self):
        for version in ("0.9.0", "0.10.0"):
            wheel = self.folder / u.filename(version)
            wheel.write_bytes(b"wheel")
            wheel.with_suffix(".sha256").write_text(hashlib.sha256(b"wheel").hexdigest())
        with patch.object(u, "remote", side_effect=OSError):
            choice, warning = u.discover(self.folder, u.REPO)
        self.assertEqual(choice.version, "0.10.0")
        self.assertTrue(warning)
        choice.path.write_bytes(b"alterado")
        with self.assertRaises(ValueError):
            u.fetch(choice)

    def test_disagree(self):
        path = self.folder / u.filename("1.0.0")
        path.write_bytes(b"x")
        path.with_suffix(".sha256").write_text("a"*64)
        with patch.object(u, "remote", return_value=u.Release("1.0.0", "b"*64)):
            with self.assertRaisesRegex(ValueError, "diverg"):
                u.discover(self.folder, u.REPO)

    def test_abort_both(self):
        log = []

        def call(target, action, **kwargs):
            log.append((target, action))
            if target and action == "commit":
                raise ValueError("falha")

        with patch.object(u, "request", side_effect=call):
            with self.assertRaises(ValueError):
                u.apply({None: "0.3.1", "Ubuntu": "0.3.1"}, "0.4.0", b"wheel")
        self.assertEqual([a for _, a in log], ["prepare", "prepare", "commit", "commit",
                                                "abort", "abort"])

    def test_github(self):
        import io
        import json
        name = u.filename("1.2.3")
        url = f"https://github.com/{u.REPO}/releases/download/v1.2.3/{name}"
        release = dict(tag_name="v1.2.3", draft=False, prerelease=False,
                       assets=[dict(name=name, browser_download_url=url, digest="sha256:"+"a"*64)])
        response = io.BytesIO(json.dumps([release, dict(release, draft=True)]).encode())
        with patch.object(u, "urlopen", return_value=response):
            self.assertEqual(u.remote(u.REPO).url, url)

    def test_selection(self):
        from argparse import Namespace
        opts = Namespace(all=True, check=False, distro=None)
        with self.assertRaises(ValueError):
            u.select(opts, True, False)
        with patch("builtins.input", return_value="Ubuntu-24.04"):
            self.assertEqual(u.select(opts, True, True), [None, "Ubuntu-24.04"])

    def test_cancellation_and_same_version(self):
        from config_setup import ui
        self.enterContext(patch.object(Path, "home", return_value=self.folder))
        self.enterContext(patch.object(u, "request", return_value={"current": "1.0.0"}))
        self.enterContext(patch.object(u, "fetch", return_value=(b"", "")))
        self.enterContext(patch.object(u.sys.stdin, "isatty", return_value=True))
        self.enterContext(patch.object(u.sys.stdout, "isatty", return_value=True))
        self.enterContext(patch.object(u, "select", return_value=[None]))
        self.enterContext(patch("config_setup.ui.confirm", return_value=False))
        apply = self.enterContext(patch.object(u, "apply"))
        for version in ["1.0.0", "1.0.1"]:
            with patch.object(u, "discover", return_value=(u.Release(version, "a"*64), "")):
                self.assertEqual(u.run(["update"], ui.Screen(False)), 0)
        self.assertIn("1.0.1", u.notice("1.0.0"))
        apply.assert_not_called()

    def test_untrusted_cwd_ignored(self):
        self.assertEqual(u.discover(None, None), (None, ""))

    def test_invalid_wheel(self):
        wheel = self.folder / u.filename("1.0.0")
        wheel.write_bytes(b"invalid")
        with self.assertRaisesRegex(ValueError, "Wheel"):
            u.fetch(u.Release("1.0.0", u.worker.digest(b"invalid"), wheel))


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        env = self.root / "venv"
        env.mkdir()
        (env / ".tothless").touch()
        self.site = env / "site"
        self.site.mkdir()
        self.enterContext(patch.object(u.worker.sys, "prefix", str(env)))
        self.enterContext(patch.object(u.worker.sysconfig, "get_path", return_value=str(self.site)))
        self.verify = self.enterContext(patch.object(u.worker, "verify"))
        self.token = "a" * 32
        self.create(self.site, "1.0.0")
        self.payload = dict(token=self.token, current="1.0.0", version="2.0.0",
                            data="YQ==", digest=u.worker.digest(b"a"))

    def create(self, folder, value):
        for name in ("config_setup", u.worker.info(value)):
            (folder / name).mkdir()
            (folder / name / "sample").write_text(value)
        (folder / u.worker.info(value) / "METADATA").write_text("Name: tothless\n")

    def action(self, action):
        return u.worker.execute(dict(self.payload, action=action))

    def prepare(self):
        with patch.object(u.worker, "unpack", side_effect=lambda d, v, dest: self.create(dest, v)):
            self.action("prepare")

    def test_failure_after_swap(self):
        self.prepare()
        self.verify.side_effect = [ValueError("failed"), None]
        with self.assertRaises(ValueError):
            self.action("commit")
        self.assertEqual(self.action("pending")["token"], self.token)
        self.action("abort")
        self.assertEqual(self.action("status")["current"], "1.0.0")
        self.assertEqual((self.site / "config_setup/sample").read_text(), "1.0.0")

    def test_corrupt_backup(self):
        self.prepare()
        self.action("commit")
        self.action("finish")
        backup = self.root / "updates" / self.token / "saved/config_setup/sample"
        backup.write_text("corrupt")
        self.payload = dict(token="b"*32, current="2.0.0", version="1.0.0")
        with self.assertRaisesRegex(ValueError, "Backup alterado"):
            self.action("prepare")
        self.assertEqual(self.action("status")["current"], "2.0.0")

    def test_interrupted_rename(self):
        self.prepare()
        saved = self.root / "updates" / self.token / "saved"
        (self.site / "config_setup").rename(saved / "config_setup")
        self.action("abort")
        self.assertEqual((self.site / "config_setup/sample").read_text(), "1.0.0")
