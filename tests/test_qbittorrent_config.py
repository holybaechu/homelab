from pathlib import Path
import runpy
import tempfile
import unittest


APP = Path(__file__).parents[1] / "kubernetes/apps/qbittorrent"
merge_config = runpy.run_path(APP / "merge.py")["merge"]

HASH = "@ByteArray(" + "A" * 22 + "==:" + "B" * 86 + "==)"


class QbittorrentConfigTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.credentials = root / "credentials"
        self.credentials.mkdir()
        self.destination = root / "qBittorrent.conf"
        self.destination.write_text("[Preferences]\nWebUI\\AuthSubnetWhitelistEnabled=true\nWebUI\\Username=old\n"
                                    "Downloads\\SavePath=/custom/\n")

    def merge(self, username, password_hash):
        (self.credentials / "username").write_text(username)
        (self.credentials / "password-hash").write_text(password_hash)
        merge_config(APP / "defaults.conf", APP / "managed.conf", self.credentials, self.destination)
        return self.destination.read_text().splitlines()

    def test_managed_settings_and_credentials_override_ui_edits(self):
        lines = self.merge("user-name.1", HASH)
        self.assertIn("WebUI\\AuthSubnetWhitelistEnabled=false", lines)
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
