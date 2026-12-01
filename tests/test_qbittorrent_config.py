import importlib.util
from pathlib import Path
import tempfile
import unittest


APP = Path(__file__).parents[1] / "kubernetes/apps/qbittorrent"
spec = importlib.util.spec_from_file_location("qbittorrent_merge", APP / "merge.py")
assert spec is not None and spec.loader is not None
qbittorrent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qbittorrent)

HASH = "@ByteArray(" + "A" * 22 + "==:" + "B" * 86 + "==)"


class QbittorrentConfigTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.credentials = root / "credentials"
        self.credentials.mkdir()
        self.destination = root / "qBittorrent.conf"
        self.destination.write_text("[Preferences]\nWebUI\\Port=9999\nWebUI\\Username=old\n"
                                    "Downloads\\SavePath=/custom/\n")

    def merge(self, username, password_hash):
        (self.credentials / "username").write_text(username)
        (self.credentials / "password-hash").write_text(password_hash)
        qbittorrent.merge(APP / "defaults.conf", APP / "managed.conf", self.credentials, self.destination)
        return self.destination.read_text().splitlines()

    def test_managed_settings_and_credentials_override_ui_edits(self):
        lines = self.merge("user-name.1", HASH)
        self.assertIn("WebUI\\Port=8080", lines)
        self.assertIn("Downloads\\SavePath=/custom/", lines)
        self.assertIn("WebUI\\Username=user-name.1", lines)
        self.assertIn(f'WebUI\\Password_PBKDF2="{HASH}"', lines)

    def test_invalid_credentials_leave_config_unchanged(self):
        original = self.destination.read_text()
        cases = [(username, HASH) for username in ("", "a\nadmin", "a\r", "a" * 65, "a=1")]
        cases += [("user", invalid) for invalid in ("", HASH + "\n", '"\nadmin', HASH[:-1])]
        for username, password_hash in cases:
            with self.subTest(username=username, password_hash=password_hash):
                with self.assertRaises(ValueError):
                    self.merge(username, password_hash)
                self.assertEqual(self.destination.read_text(), original)


if __name__ == "__main__":
    unittest.main()
