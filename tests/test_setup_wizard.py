# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for the complete interactive setup wizard."""

import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from leantime_cli.leantime_config import (
    config_location,
    load_config,
    save_config,
)
from leantime_cli.setup import SetupCancelled, run_setup


class SetupWizardTests(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        environment = patch.dict(
            os.environ,
            {"XDG_CONFIG_HOME": directory.name},
        )
        environment.start()
        self.addCleanup(environment.stop)

        self.config = {
            "LEANTIME_URL": "https://example.invalid",
            "LEANTIME_PAT": "secret-test-token",
        }

        self.project = {"id": 3, "name": "Inbox"}
        self.projects = [self.project]
        self.api = Mock()

        self.connection = self.start_patch(
            "leantime_cli.setup.connect_interactively",
            return_value=(self.config, self.api, self.projects),
        )

        self.select = self.start_patch(
            "leantime_cli.setup.select_inbox",
            return_value=self.project,
        )

        self.review = self.start_patch(
            "leantime_cli.setup.review_configuration",
            return_value=True,
        )

        self.output = self.start_patch("builtins.print")

    def start_patch(self, target, **kwargs):
        patcher = patch(target, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_save_existing_inbox(self):
        self.assertEqual(run_setup(), 0)
        self.assertEqual(load_config()["LEANTIME_INBOX"], "3")
        self.api.create_project.assert_not_called()
        self.api.session.close.assert_called_once()

        self.assertNotIn(
            "secret-test-token",
            str(self.output.call_args_list),
        )

    def test_create_new_inbox(self):
        self.select.return_value = {
            "id": None,
            "name": "Quick Tasks",
            "description": "Tasks to review later.",
        }

        self.api.create_project.return_value = 8

        self.assertEqual(run_setup(), 0)

        self.api.create_project.assert_called_once_with(
            "Quick Tasks",
            "Tasks to review later.",
        )

        self.assertEqual(load_config()["LEANTIME_INBOX"], "8")

    def test_return_from_review(self):
        self.review.side_effect = [False, True]

        self.assertEqual(run_setup(), 0)
        self.assertEqual(self.select.call_count, 2)
        self.connection.assert_called_once()

    def test_cancel_before_saving(self):
        self.review.side_effect = SetupCancelled()

        self.assertEqual(run_setup(), 0)
        self.assertFalse(config_location().exists())
        self.api.create_project.assert_not_called()
        self.api.session.close.assert_called_once()

    def test_decline_reconfiguration(self):
        save_config(dict(self.config, LEANTIME_INBOX="7"))
        original = config_location().read_bytes()

        with patch("builtins.input", return_value="n"):
            self.assertEqual(run_setup(), 0)

        self.connection.assert_not_called()
        self.assertEqual(config_location().read_bytes(), original)

    def test_confirm_reconfiguration(self):
        save_config(dict(self.config, LEANTIME_INBOX="7"))

        with patch("builtins.input", return_value="y"):
            self.assertEqual(run_setup(), 0)

        self.assertEqual(load_config()["LEANTIME_INBOX"], "3")

        self.review.assert_called_once_with(
            self.config,
            self.project,
            replacing=True,
        )

    def test_failed_project_creation_does_not_save(self):
        self.select.return_value = {
            "id": None,
            "name": "Quick Tasks",
        }

        self.api.create_project.side_effect = RuntimeError(
            "Simulated API failure"
        )

        self.assertEqual(run_setup(), 1)
        self.assertFalse(config_location().exists())
        self.api.session.close.assert_called_once()

    def test_save_failure_after_project_creation(self):
        self.select.return_value = {
            "id": None,
            "name": "Quick Tasks",
        }

        self.api.create_project.return_value = 8

        with patch(
            "leantime_cli.setup.save_config",
            side_effect=OSError("Simulated write failure"),
        ):
            self.assertEqual(run_setup(), 1)

        self.assertFalse(config_location().exists())

        self.output.assert_any_call(
            "Project #8 was created successfully."
        )

    def test_keyboard_interrupt(self):
        self.select.side_effect = KeyboardInterrupt()

        self.assertEqual(run_setup(), 130)
        self.assertFalse(config_location().exists())
        self.api.session.close.assert_called_once()

    def test_cancel_connection(self):
        self.connection.return_value = None

        self.assertEqual(run_setup(), 0)
        self.assertFalse(config_location().exists())
        self.select.assert_not_called()


if __name__ == "__main__":
    unittest.main()
