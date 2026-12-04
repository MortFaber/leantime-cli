# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for reviewing setup configuration."""

import unittest
from unittest.mock import patch

from leantime_cli.setup import (
    SetupCancelled,
    review_configuration,
)


@patch("builtins.print")
class SetupReviewTests(unittest.TestCase):

    def setUp(self):
        self.config = {
            "LEANTIME_URL": "https://example.invalid",
            "LEANTIME_PAT": "secret-test-token",
        }

        self.project = {
            "id": 3,
            "name": "Inbox",
        }

    def review(self, answers, project=None, replacing=False):
        if project is None:
            project = self.project

        with patch("builtins.input", side_effect=answers):
            return review_configuration(
                self.config,
                project,
                replacing=replacing,
            )

    def test_confirm_existing_project(self, output):
        self.assertTrue(self.review(["y"]))

        displayed = str(output.call_args_list)

        self.assertIn("Inbox [#3]", displayed)
        self.assertNotIn("secret-test-token", displayed)

    def test_review_new_project(self, output):
        project = {
            "id": None,
            "name": "Quick Tasks",
            "description": "Tasks to organise later.",
        }

        self.assertTrue(self.review(["y"], project))

        displayed = str(output.call_args_list)

        self.assertIn("Quick Tasks (new project)", displayed)
        self.assertIn("Tasks to organise later.", displayed)
        self.assertIn("Create the Quick Tasks project", displayed)

    def test_warn_about_replacement(self, output):
        self.assertTrue(self.review(["y"], replacing=True))

        self.assertIn(
            "Replace your existing connection settings",
            str(output.call_args_list),
        )

    def test_return_to_inbox_configuration(self, output):
        self.assertFalse(self.review(["b"]))

    def test_confirm_cancellation(self, output):
        with self.assertRaises(SetupCancelled):
            self.review(["q", "y"])

    def test_decline_cancellation(self, output):
        self.assertTrue(self.review(["q", "n", "y"]))

    def test_requires_explicit_confirmation(self, output):
        self.assertTrue(self.review(["", "invalid", "y"]))

        output.assert_any_call("Please select y, b or q.")


if __name__ == "__main__":
    unittest.main()
