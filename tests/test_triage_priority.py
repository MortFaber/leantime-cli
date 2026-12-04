# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for interactive priority changes."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from leantime_cli.leantime_api import LeantimeError
from leantime_cli.triage import TriageExit, change_priority


class TriagePriorityTests(unittest.TestCase):

    def setUp(self):
        self.api = Mock()

        self.api.priorities.return_value = {
            "3": "Medium",
            "1": "Critical",
            "5": "Lowest",
            "2": "High",
            "4": "Low",
        }

        self.api.update_task.return_value = True

        self.task = {
            "id": 11,
            "headline": "Example task",
            "priority": "2",
        }

        self.output = io.StringIO()
        self.enterContext(redirect_stdout(self.output))

    def change(self, answers):
        with patch("builtins.input", side_effect=answers):
            return change_priority(self.api, self.task)

    def test_confirm_priority_change(self):
        self.assertTrue(self.change(["3"]))

        self.api.update_task.assert_called_once_with(
            11, priority=3
        )

        self.assertEqual(self.task["priority"], 3)

        output = self.output.getvalue()

        self.assertIn("2. High (current)", output)
        self.assertIn(
            "Priority changed from High to Medium.",
            output,
        )

    def test_remove_priority(self):
        self.assertTrue(self.change(["6"]))

        self.api.update_task.assert_called_once_with(
            11, priority=""
        )

        self.assertEqual(self.task["priority"], "")

    def test_dynamic_priority_labels(self):
        self.api.priorities.return_value = {
            "2": "Important",
            "8": "Routine",
        }

        self.assertTrue(self.change(["2"]))

        self.api.update_task.assert_called_once_with(
            11, priority=8
        )

        self.assertIn(
            "1. Important (current)",
            self.output.getvalue(),
        )

    def test_select_current_priority(self):
        self.assertFalse(self.change(["2"]))

        self.api.update_task.assert_not_called()

    def test_back_to_current_task(self):
        self.assertFalse(self.change(["b"]))

        self.api.update_task.assert_not_called()

    def test_change_from_unset_priority(self):
        self.task["priority"] = None

        self.assertTrue(self.change(["2"]))

        self.api.update_task.assert_called_once_with(
            11, priority=2
        )

    def test_change_from_unknown_priority(self):
        self.task["priority"] = 99

        self.assertTrue(self.change(["4"]))

        self.api.update_task.assert_called_once_with(
            11, priority=4
        )

    def test_exit_without_changes(self):
        for answers in (
            ["q"],
        ):
            with self.subTest(answers=answers):
                with self.assertRaises(TriageExit):
                    self.change(answers)

        self.api.update_task.assert_not_called()

    def test_invalid_menu_choices(self):
        self.assertTrue(self.change([
            "", "invalid", "0", "99", "3",
        ]))

        self.api.update_task.assert_called_once_with(
            11, priority=3
        )

    def test_failed_update_preserves_local_priority(self):
        self.api.update_task.side_effect = LeantimeError(
            "Simulated update failure"
        )

        with self.assertRaises(LeantimeError):
            self.change(["3"])

        self.assertEqual(self.task["priority"], "2")


if __name__ == "__main__":
    unittest.main()
