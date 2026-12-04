# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from leantime_cli.leantime_config import config_path, load_config


class ConfigTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.home = self.root / "home"
        self.config_home = self.root / "config"

        self.preferred = (
            self.config_home / "leantime-cli" / ".env"
        )

        self.default = (
            self.home / ".config" / "leantime-cli" / ".env"
        )

        home_patch = patch(
            "leantime_cli.leantime_config.Path.home",
            return_value=self.home,
        )
        home_patch.start()
        self.addCleanup(home_patch.stop)

        env_patch = patch.dict(
            os.environ,
            {"XDG_CONFIG_HOME": str(self.config_home)},
        )
        env_patch.start()
        self.addCleanup(env_patch.stop)

    def write_config(self, path=None, extra=""):
        path = path or self.preferred
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "LEANTIME_URL=http://localhost:8080\n"
            "LEANTIME_PAT=fake-test-token\n"
            + extra,
            encoding="utf-8",
        )

    def test_xdg_configuration(self):
        self.write_config()
        self.assertEqual(config_path(), self.preferred)

    def test_default_configuration(self):
        os.environ.pop("XDG_CONFIG_HOME", None)
        self.write_config(self.default)
        self.assertEqual(config_path(), self.default)

    def test_relative_xdg_path_ignored(self):
        os.environ["XDG_CONFIG_HOME"] = "relative/path"
        self.write_config(self.default)
        self.assertEqual(config_path(), self.default)

    def test_empty_xdg_path_ignored(self):
        os.environ["XDG_CONFIG_HOME"] = ""
        self.write_config(self.default)
        self.assertEqual(config_path(), self.default)

    def test_missing_configuration(self):
        with self.assertRaises(FileNotFoundError) as error:
            load_config()

        message = str(error.exception)
        self.assertIn("Leantime configuration not found", message)
        self.assertIn("lean setup", message)
        self.assertIn(str(self.preferred), message)

    def test_default_inbox(self):
        self.write_config()
        self.assertEqual(
            load_config()["LEANTIME_INBOX"], "Inbox"
        )

    def test_custom_inbox(self):
        self.write_config(extra="LEANTIME_INBOX=Tasks\n")
        self.assertEqual(
            load_config()["LEANTIME_INBOX"], "Tasks"
        )

    def test_missing_token(self):
        self.write_config(extra="LEANTIME_PAT=\n")
        with self.assertRaisesRegex(ValueError, "LEANTIME_PAT") as error:
            load_config()

        message = str(error.exception)
        self.assertIn("lean setup", message)
        self.assertIn(str(self.preferred), message)

    def test_missing_url(self):
        self.write_config(extra="LEANTIME_URL=\n")
        with self.assertRaisesRegex(ValueError, "LEANTIME_URL") as error:
            load_config()

        message = str(error.exception)
        self.assertIn("lean setup", message)
        self.assertIn(str(self.preferred), message)

    def test_invalid_configuration(self):
        self.write_config(extra="invalid configuration\n")
        with self.assertRaises(ValueError) as error:
            load_config()

        message = str(error.exception)
        self.assertIn("Invalid configuration entry on line 3", message)
        self.assertIn("lean setup", message)
        self.assertIn(str(self.preferred), message)


if __name__ == "__main__":
    unittest.main()
