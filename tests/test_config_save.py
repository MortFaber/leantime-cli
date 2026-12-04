# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for securely saving user configuration."""

import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from leantime_cli.leantime_config import (
    config_location,
    load_config,
    save_config,
)


class ConfigSaveTests(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        environment = patch.dict(
            os.environ,
            {"XDG_CONFIG_HOME": directory.name},
        )

        environment.start()
        self.addCleanup(environment.stop)

        self.path = (
            Path(directory.name) / "leantime-cli" / ".env"
        )

        self.config = {
            "LEANTIME_URL": "https://example.invalid",
            "LEANTIME_PAT": "test-token",
            "LEANTIME_INBOX": "Inbox",
        }

    def test_location_without_existing_file(self):
        self.assertEqual(config_location(), self.path)
        self.assertFalse(self.path.exists())

    def test_save_and_load(self):
        self.assertEqual(save_config(self.config), self.path)
        self.assertEqual(load_config(), self.config)

    def test_private_permissions(self):
        save_config(self.config)

        self.assertEqual(
            stat.S_IMODE(self.path.stat().st_mode),
            0o600,
        )

        self.assertEqual(
            stat.S_IMODE(self.path.parent.stat().st_mode),
            0o700,
        )

    def test_default_inbox(self):
        del self.config["LEANTIME_INBOX"]

        save_config(self.config)

        self.assertEqual(load_config()["LEANTIME_INBOX"], "Inbox")

    def test_refuses_accidental_overwrite(self):
        save_config(self.config)

        original = self.path.read_bytes()
        self.config["LEANTIME_PAT"] = "replacement-token"

        with self.assertRaises(FileExistsError):
            save_config(self.config)

        self.assertEqual(self.path.read_bytes(), original)

    def test_explicit_overwrite(self):
        save_config(self.config)

        self.config["LEANTIME_PAT"] = "replacement-token"

        save_config(self.config, overwrite=True)

        self.assertEqual(load_config(), self.config)

    def test_rejects_missing_token(self):
        del self.config["LEANTIME_PAT"]

        with self.assertRaises(ValueError):
            save_config(self.config)

        self.assertFalse(self.path.exists())

    def test_rejects_multiline_values(self):
        self.config["LEANTIME_PAT"] = "first\nsecond"

        with self.assertRaises(ValueError):
            save_config(self.config)

        self.assertFalse(self.path.exists())

    def test_failed_replacement_preserves_configuration(self):
        save_config(self.config)
        original = self.path.read_bytes()

        self.config["LEANTIME_PAT"] = "replacement-token"

        with patch(
            "leantime_cli.leantime_config.os.replace",
            side_effect=OSError("Simulated write failure"),
        ):
            with self.assertRaises(OSError):
                save_config(self.config, overwrite=True)

        self.assertEqual(self.path.read_bytes(), original)

        self.assertEqual(
            list(self.path.parent.iterdir()),
            [self.path],
        )


if __name__ == "__main__":
    unittest.main()
