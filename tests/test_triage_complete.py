# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for completing tasks during interactive triage."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from leantime_cli.leantime_api import LeantimeError
from leantime_cli.triage import TriageExit, complete_task


class TriageCompleteTests(unittest.TestCase):

    def setUp(self):
        self.api = Mock()

        self.task = {
            "id": 11,
            "projectId": 3,
            "headline": "Example task",
            "status": 3,
            "priority": 2,
        }

        self.api.statuses.return_value = {
            "3": {
                "statusType": "NEW",
                "kanbanCol": True,
            },
            "0": {
                "statusType": "DONE",
                "kanbanCol": True,
            },
        }

        self.api.update_task.return_value = True

        self.output = io.StringIO()
        self.enterContext(redirect_stdout(self.output))

    def complete(self, answers):
        with patch("builtins.input", side_effect=answers):
            return complete_task(self.api, self.task)

    def test_confirm_completion(self):
        self.assertTrue(self.complete(["y"]))

        self.api.statuses.assert_called_once_with(3)

        self.api.update_task.assert_called_once_with(
            11, status=0
        )

        self.assertIn(
            "Completed task #11.",
            self.output.getvalue(),
        )

    def test_custom_done_status(self):
        self.api.statuses.return_value = {
            "-1": {
                "statusType": "DONE",
                "kanbanCol": False,
            },
            "8": {
                "statusType": "DONE",
                "kanbanCol": True,
            },
        }

        self.assertTrue(self.complete(["y"]))

        self.api.update_task.assert_called_once_with(
            11, status=8
        )

        self.assertEqual(self.task["status"], 8)
        self.assertEqual(self.task["statusType"], "DONE")

    def test_back_without_completion(self):
        self.assertFalse(self.complete(["b"]))

        self.api.statuses.assert_not_called()
        self.api.update_task.assert_not_called()

    def test_exit_without_completion(self):
        with self.assertRaises(TriageExit):
            self.complete(["q"])

        self.api.update_task.assert_not_called()

    def test_requires_explicit_confirmation(self):
        self.assertTrue(self.complete([
            "", "invalid", "y",
        ]))

        self.api.update_task.assert_called_once_with(
            11, status=0
        )

        self.assertIn(
            "Please select y, b or q.",
            self.output.getvalue(),
        )

    def test_already_completed_task(self):
        self.task["status"] = 0

        self.assertFalse(self.complete([]))

        self.api.statuses.assert_not_called()
        self.api.update_task.assert_not_called()

    def test_missing_done_status(self):
        self.api.statuses.return_value = {
            "3": {
                "statusType": "NEW",
                "kanbanCol": True,
            },
        }

        with self.assertRaisesRegex(
            ValueError, "No suitable DONE status found"
        ):
            self.complete(["y"])

        self.api.update_task.assert_not_called()

    def test_failed_completion(self):
        self.api.update_task.side_effect = LeantimeError(
            "Simulated completion failure"
        )

        original = dict(self.task)

        with self.assertRaises(LeantimeError):
            self.complete(["y"])

        self.assertEqual(self.task, original)

        self.assertNotIn(
            "Completed task #11.",
            self.output.getvalue(),
        )


if __name__ == "__main__":
    unittest.main()
