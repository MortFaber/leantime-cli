# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for moving tasks during interactive triage."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from leantime_cli.triage import (
    TriageExit,
    move_to_existing_project,
)


class TriageMoveTests(unittest.TestCase):

    def setUp(self):
        self.api = Mock()

        self.task = {
            "id": 11,
            "projectId": 3,
            "headline": "Example task",
            "status": 3,
        }

        self.api.projects.return_value = [
            {"id": 7, "name": "Website"},
            {"id": 3, "name": "Inbox"},
            {"id": 4, "name": "Infrastructure"},
        ]

        self.api.statuses.return_value = {
            "3": {
                "statusType": "NEW",
                "name": "New",
            },
        }

        self.api.move_task.return_value = True

        self.output = io.StringIO()
        self.enterContext(redirect_stdout(self.output))

    def move(self, answers):
        with patch("builtins.input", side_effect=answers):
            return move_to_existing_project(
                self.api, self.task
            )

    def assert_no_writes(self):
        self.api.move_task.assert_not_called()
        self.api.create_project.assert_not_called()
        self.api.update_task.assert_not_called()

    def test_confirm_move(self):
        self.assertTrue(self.move(["1", "y"]))

        self.api.move_task.assert_called_once_with(11, 4)

        output = self.output.getvalue()

        self.assertIn("1. Infrastructure [#4]", output)
        self.assertIn("2. Website [#7]", output)
        self.assertNotIn("Inbox [#3]", output)
        self.assertIn("From: Inbox", output)
        self.assertIn("To:   Infrastructure", output)
        self.assertIn("Moved task #11", output)

    def test_back_to_current_task(self):
        self.assertFalse(self.move(["b"]))
        self.assert_no_writes()

    def test_decline_movement(self):
        self.assertFalse(self.move(["1", "n"]))
        self.assert_no_writes()

    def test_choose_another_destination(self):
        self.assertTrue(
            self.move(["1", "b", "2", "y"])
        )

        self.api.move_task.assert_called_once_with(11, 7)

    def test_no_available_destinations(self):
        self.api.projects.return_value = [
            {"id": 3, "name": "Inbox"},
        ]

        self.assertFalse(self.move([]))
        self.assert_no_writes()

        self.assertIn(
            "There are no other projects available.",
            self.output.getvalue(),
        )

    def test_invalid_selections(self):
        self.assertTrue(
            self.move([
                "", "invalid", "0", "99", "1",
                "", "invalid", "y",
            ])
        )

        self.api.move_task.assert_called_once_with(11, 4)

    def test_exit_project_selection(self):
        with self.assertRaises(TriageExit):
            self.move(["q"])

        self.assert_no_writes()

    def test_exit_confirmation(self):
        with self.assertRaises(TriageExit):
            self.move(["1", "q"])

        self.assert_no_writes()

    def test_incompatible_status_prevents_movement(self):
        self.api.statuses.side_effect = [
            {
                "3": {
                    "statusType": "NEW",
                    "name": "New",
                },
            },
            {
                "3": {
                    "statusType": "DONE",
                    "name": "Done",
                },
            },
        ]

        with self.assertRaisesRegex(
            ValueError, "incompatible"
        ):
            self.move(["1", "y"])

        self.assert_no_writes()


if __name__ == "__main__":
    unittest.main()
