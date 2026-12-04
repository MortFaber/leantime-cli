# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for interactive task editing."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from leantime_cli.leantime_api import LeantimeError
from leantime_cli.triage import TriageExit, edit_task


class TriageEditTests(unittest.TestCase):

    def setUp(self):
        self.api = Mock()
        self.api.update_task.return_value = True

        self.task = {
            "id": 11,
            "headline": "Original title",
            "description": "Original description",
        }

        self.output = io.StringIO()
        self.enterContext(redirect_stdout(self.output))

    def edit(self, answers):
        with patch("builtins.input", side_effect=answers):
            return edit_task(self.api, self.task)

    def test_change_title(self):
        self.assertTrue(self.edit([
            "1", "Updated title", "y",
        ]))

        self.api.update_task.assert_called_once_with(
            11, headline="Updated title"
        )

        self.assertEqual(
            self.task["headline"], "Updated title"
        )

        self.assertEqual(
            self.task["description"], "Original description"
        )

    def test_change_description(self):
        self.assertTrue(self.edit([
            "2", "Updated description", "y",
        ]))

        self.api.update_task.assert_called_once_with(
            11, description="Updated description"
        )

        self.assertEqual(
            self.task["description"], "Updated description"
        )

        self.assertEqual(
            self.task["headline"], "Original title"
        )

    def test_remove_description(self):
        self.assertTrue(self.edit(["3", "y"]))

        self.api.update_task.assert_called_once_with(
            11, description=""
        )

        self.assertEqual(self.task["description"], "")

    def test_remove_missing_description(self):
        self.task["description"] = None

        self.assertFalse(self.edit(["3"]))

        self.api.update_task.assert_not_called()

    def test_unchanged_title(self):
        self.assertFalse(self.edit([
            "1", "Original title",
        ]))

        self.api.update_task.assert_not_called()

    def test_reject_empty_title_and_description(self):
        self.assertTrue(self.edit([
            "1", "", "   ", "b",
            "2", "", "New description", "y",
        ]))

        self.api.update_task.assert_called_once_with(
            11, description="New description"
        )

        output = self.output.getvalue()

        self.assertIn("Task title cannot be empty.", output)
        self.assertIn("Use Remove description", output)

    def test_back_to_current_task(self):
        self.assertFalse(self.edit(["b"]))

        self.api.update_task.assert_not_called()

    def test_return_from_confirmation(self):
        self.assertTrue(self.edit([
            "1", "Discarded title", "b",
            "2", "New description", "y",
        ]))

        self.api.update_task.assert_called_once_with(
            11, description="New description"
        )

    def test_decline_changes(self):
        self.assertFalse(self.edit([
            "1", "Updated title", "n",
        ]))

        self.api.update_task.assert_not_called()

        self.assertEqual(
            self.task["headline"], "Original title"
        )

    def test_exit_without_changes(self):
        for answers in (
            ["q"],
            ["1", "q"],
            ["2", "Updated description", "q"],
            ["3", "q"],
        ):
            with self.subTest(answers=answers):
                with self.assertRaises(TriageExit):
                    self.edit(answers)

        self.api.update_task.assert_not_called()

    def test_failed_update_preserves_local_task(self):
        self.api.update_task.side_effect = LeantimeError(
            "Simulated update failure"
        )

        original = dict(self.task)

        with self.assertRaises(LeantimeError):
            self.edit(["1", "Updated title", "y"])

        self.assertEqual(self.task, original)


if __name__ == "__main__":
    unittest.main()
