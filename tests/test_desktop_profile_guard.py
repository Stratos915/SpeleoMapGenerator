"""Safety guard regression tests; never use real user profiles."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from desktop_profile_guard import validate_profile


class ProfileGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.profile = self.root / "profiles" / "smg_test_124"
        self.plugins = self.profile / "python" / "plugins"
        self.plugins.mkdir(parents=True)

    def test_isolated_profile_matches(self):
        self.assertEqual(validate_profile(self.profile, self.plugins, str(self.root),
                                          "smg_test_124"), self.profile)

    def test_reject_ordinary_profile(self):
        with self.assertRaises(RuntimeError):
            validate_profile(self.root / "default", self.plugins, str(self.root),
                             "smg_test_124")

    def test_reject_other_plugin_directory(self):
        with self.assertRaises(RuntimeError):
            validate_profile(self.profile, self.root / "plugins", str(self.root),
                             "smg_test_124")

    def test_reject_missing_identity(self):
        with self.assertRaises(RuntimeError):
            validate_profile(self.profile, self.plugins, None, "smg_test_124")
        with self.assertRaises(RuntimeError):
            validate_profile(self.profile, self.plugins, str(self.root), "default")

    def test_reject_symlinked_destination(self):
        self.plugins.rmdir()
        outside = self.root / "outside"
        outside.mkdir()
        self.plugins.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(RuntimeError):
            validate_profile(self.profile, self.plugins, str(self.root), "smg_test_124")
