# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for interactive inbox triage."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from leantime_cli.triage import (
    load_inbox,
    show_triage_task,
    prompt_action,
)


class TriageTests(unittest.TestCase):

    def setUp(self):
        self.api = Mock()

        self.inbox = {
            "id": 3,
            "name": "Inbox",
        }

        self.api.projects.return_value = [
            self.inbox,
            {"id": 4, "name": "Infrastructure"},
        ]

        self.api.tasks.return_value = []

        self.output = io.StringIO()
        self.enterContext(redirect_stdout(self.output))

    def task(self, **fields):
        return {
            "id": 12,
            "projectId": 3,
            "headline": "Review server security",
            "description": "Review firewall rules.",
            "type": "task",
            "priority": 3,
            "status": 3,
            **fields,
        }

    def test_load_configured_inbox_by_name(self):
        task = self.task()
        self.api.tasks.return_value = [task]

        inbox, tasks = load_inbox(self.api, "Inbox")

        self.assertEqual(inbox, self.inbox)
        self.assertEqual(tasks, [task])
        self.api.tasks.assert_called_once_with(3)

    def test_load_configured_inbox_by_id(self):
        inbox, tasks = load_inbox(self.api, "3")

        self.assertEqual(inbox, self.inbox)
        self.assertEqual(tasks, [])

    def test_exclude_completed_and_unrelated_tasks(self):
        outstanding = self.task(id=12)

        self.api.tasks.return_value = [
            outstanding,
            self.task(id=13, status=0),
            self.task(id=14, status=-1),
            self.task(id=15, statusType="DONE"),
            self.task(id=16, projectId=4),
            self.task(id=17, type="milestone"),
        ]

        inbox, tasks = load_inbox(self.api, "Inbox")

        self.assertEqual(tasks, [outstanding])

    def test_sort_tasks_by_priority_and_title(self):
        self.api.tasks.return_value = [
            self.task(id=12, priority=4),
            self.task(id=13, priority=2, headline="Zulu"),
            self.task(id=14, priority=2, headline="Alpha"),
            self.task(id=15, priority=1),
            self.task(id=16, priority=None),
        ]

        inbox, tasks = load_inbox(self.api, "Inbox")

        self.assertEqual(
            [task["id"] for task in tasks],
            [15, 14, 13, 12, 16],
        )

    def test_display_task_and_menu(self):
        show_triage_task(self.task(), 2, 8)

        output = self.output.getvalue()

        self.assertIn("Task 2 of 8", output)
        self.assertIn("#12 Review server security", output)
        self.assertIn("Priority: Medium", output)
        self.assertIn("Status:   New", output)
        self.assertIn("Review firewall rules.", output)

        for option in (
            "1. Move to an existing project",
            "2. Move to a new project",
            "3. Change priority",
            "4. Edit task",
            "5. Complete task",
            "6. Skip for now",
            "q. Exit triage",
        ):
            self.assertIn(option, output)

    def test_display_missing_description(self):
        show_triage_task(
            self.task(description=None),
            1,
            1,
        )

        self.assertIn(
            "Description:\nNot set",
            self.output.getvalue(),
        )

    def test_accept_all_valid_menu_actions(self):
        for option in ("1", "2", "3", "4", "5", "6", "q"):
            with self.subTest(option=option):
                with patch("builtins.input", return_value=option):
                    self.assertEqual(prompt_action(), option)

    def test_retry_invalid_menu_actions(self):
        with patch(
            "builtins.input",
            side_effect=["", "invalid", "0", "7", " Q "],
        ):
            self.assertEqual(prompt_action(), "q")

        self.assertIn(
            "Please select an option",
            self.output.getvalue(),
        )


if __name__ == "__main__":
    unittest.main()
