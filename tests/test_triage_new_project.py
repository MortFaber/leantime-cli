# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for creating destination projects during triage."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from leantime_cli.leantime_api import LeantimeError
from leantime_cli.triage import (
    TriageExit,
    move_to_new_project,
)


class TriageNewProjectTests(unittest.TestCase):

    def setUp(self):
        self.api = Mock()

        self.task = {
            "id": 11,
            "projectId": 3,
            "headline": "Example task",
            "status": 3,
        }

        self.api.projects.return_value = [
            {"id": 3, "name": "Inbox"},
            {"id": 4, "name": "Infrastructure"},
        ]

        self.api.statuses.return_value = {
            "3": {
                "statusType": "NEW",
                "name": "New",
            },
        }

        self.api.create_project.return_value = 8
        self.api.move_task.return_value = True

        self.output = io.StringIO()
        self.enterContext(redirect_stdout(self.output))

    def move(self, answers):
        with patch("builtins.input", side_effect=answers):
            return move_to_new_project(self.api, self.task)

    def assert_no_writes(self):
        self.api.create_project.assert_not_called()
        self.api.move_task.assert_not_called()
        self.api.update_task.assert_not_called()

    def test_create_project_and_move(self):
        self.assertTrue(self.move([
            "Server maintenance",
            "Maintain server configuration.",
            "y",
        ]))

        self.api.create_project.assert_called_once_with(
            "Server maintenance",
            "Maintain server configuration.",
        )

        self.api.move_task.assert_called_once_with(11, 8)

        output = self.output.getvalue()

        self.assertIn("Created project #8", output)
        self.assertIn(
            "Moved task #11 to Server maintenance.",
            output,
        )

    def test_reject_empty_and_duplicate_names(self):
        self.assertTrue(self.move([
            "",
            "  INBOX  ",
            "infrastructure",
            "n",
            "New project",
            "",
            "y",
        ]))

        self.api.create_project.assert_called_once_with(
            "New project",
            "",
        )

        self.assertIn(
            "A project with that name already exists.",
            self.output.getvalue(),
        )

    def test_back_from_project_name(self):
        self.assertFalse(self.move(["b"]))
        self.assert_no_writes()

    def test_back_from_description(self):
        self.assertTrue(self.move([
            "First name",
            "b",
            "Second name",
            "",
            "y",
        ]))

        self.api.create_project.assert_called_once_with(
            "Second name",
            "",
        )

    def test_change_details_from_confirmation(self):
        self.assertTrue(self.move([
            "First name",
            "First description",
            "b",
            "Second name",
            "Second description",
            "y",
        ]))

        self.api.create_project.assert_called_once_with(
            "Second name",
            "Second description",
        )

    def test_decline_creation_and_movement(self):
        self.assertFalse(self.move([
            "New project",
            "",
            "n",
        ]))

        self.assert_no_writes()

    def test_exit_before_confirmation(self):
        for answers in (
            ["q"],
            ["New project", "q"],
            ["New project", "", "q"],
        ):
            with self.subTest(answers=answers):
                with self.assertRaises(TriageExit):
                    self.move(answers)

        self.assert_no_writes()

    def test_requires_explicit_confirmation(self):
        self.assertTrue(self.move([
            "New project",
            "",
            "",
            "invalid",
            "y",
        ]))

        self.api.create_project.assert_called_once()

    def test_failed_project_creation_prevents_move(self):
        self.api.create_project.side_effect = LeantimeError(
            "Simulated creation failure"
        )

        with self.assertRaisesRegex(
            RuntimeError, "Could not confirm project creation"
        ):
            self.move(["New project", "", "y"])

        self.api.move_task.assert_not_called()

    def test_failed_movement_reports_created_project(self):
        self.api.move_task.side_effect = LeantimeError(
            "Simulated movement failure"
        )

        with self.assertRaisesRegex(
            RuntimeError, "Project #8 was created"
        ):
            self.move(["New project", "", "y"])

        self.api.create_project.assert_called_once()
        self.api.move_task.assert_called_once_with(11, 8)


    def test_accept_existing_project(self):
        self.assertTrue(self.move([
            "  INFRASTRUCTURE  ",
            "y",
        ]))

        self.api.create_project.assert_not_called()
        self.api.move_task.assert_called_once_with(11, 4)

    def test_current_project_cannot_be_destination(self):
        self.assertFalse(self.move([
            "Inbox",
            "b",
        ]))

        self.assert_no_writes()

        self.assertIn(
            "The task is already in this project.",
            self.output.getvalue(),
        )

    def test_ambiguous_existing_project_name(self):
        self.api.projects.return_value.append({
            "id": 9,
            "name": "Infrastructure",
        })

        self.assertFalse(self.move([
            "Infrastructure",
            "b",
        ]))

        self.assert_no_writes()

        self.assertIn(
            "Multiple projects have this name.",
            self.output.getvalue(),
        )

    def test_exit_existing_project_offer(self):
        with self.assertRaises(TriageExit):
            self.move(["Infrastructure", "q"])

        self.assert_no_writes()

    def test_existing_project_status_compatibility(self):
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

        with self.assertRaisesRegex(ValueError, "incompatible"):
            self.move(["Infrastructure", "y"])

        self.assert_no_writes()


if __name__ == "__main__":
    unittest.main()
