# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for complete interactive triage sessions."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from leantime_cli.leantime_api import LeantimeError
from leantime_cli.triage import TriageExit, run_triage


class TriageSessionTests(unittest.TestCase):

    def setUp(self):
        self.api = Mock()

        self.api.projects.return_value = [
            {"id": 3, "name": "Inbox"},
        ]

        self.tasks = [
            self.task(11),
            self.task(12),
            self.task(13),
            self.task(14),
        ]

        self.api.tasks.return_value = self.tasks

        self.output = io.StringIO()
        self.enterContext(redirect_stdout(self.output))

        self.move_existing = self.mock_action(
            "move_to_existing_project"
        )
        self.move_new = self.mock_action(
            "move_to_new_project"
        )
        self.priority = self.mock_action(
            "change_priority"
        )
        self.edit = self.mock_action("edit_task")
        self.complete = self.mock_action("complete_task")

    def task(self, task_id):
        return {
            "id": task_id,
            "projectId": 3,
            "headline": f"Task {task_id}",
            "type": "task",
            "status": 3,
            "priority": 2,
            "description": "",
        }

    def mock_action(self, name):
        return self.enterContext(
            patch(
                f"leantime_cli.triage.{name}",
                return_value=True,
            )
        )

    def run_session(self, answers):
        with patch("builtins.input", side_effect=answers):
            return run_triage(self.api, "Inbox")

    def assert_count(self, label, count):
        self.assertIn(
            f"  {label:<20}{count}",
            self.output.getvalue(),
        )

    def test_complete_session(self):
        self.api.tasks.side_effect = [
            self.tasks,
            [self.tasks[3]],
        ]

        result = self.run_session([
            "3", "4", "4", "1",
            "2",
            "5", "",
            "6",
        ])

        self.assertEqual(result, 0)

        self.priority.assert_called_once_with(
            self.api, self.tasks[0]
        )

        self.move_existing.assert_called_once_with(
            self.api, self.tasks[0]
        )

        self.move_new.assert_called_once_with(
            self.api, self.tasks[1]
        )

        self.complete.assert_called_once_with(
            self.api, self.tasks[2]
        )

        self.assertEqual(self.edit.call_count, 2)

        self.assert_count("Tasks reviewed:", 4)
        self.assert_count("Tasks moved:", 2)
        self.assert_count("Tasks completed:", 1)
        self.assert_count("Tasks edited:", 1)
        self.assert_count("Priorities changed:", 1)
        self.assert_count("Tasks skipped:", 1)

        self.assertIn(
            "1 outstanding task remains",
            self.output.getvalue(),
        )

    def test_cancelled_actions_keep_current_task(self):
        self.move_existing.return_value = False
        self.move_new.return_value = False
        self.priority.return_value = False
        self.edit.return_value = False
        self.complete.return_value = False

        self.assertEqual(
            self.run_session(["1", "2", "3", "4", "5", "q"]),
            0,
        )

        for action in (
            self.move_existing,
            self.move_new,
            self.priority,
            self.edit,
            self.complete,
        ):
            action.assert_called_once_with(
                self.api, self.tasks[0]
            )

        self.assert_count("Tasks reviewed:", 1)
        self.assert_count("Tasks moved:", 0)
        self.assert_count("Tasks completed:", 0)
        self.assert_count("Tasks edited:", 0)
        self.assert_count("Priorities changed:", 0)
        self.assert_count("Tasks skipped:", 0)

    def test_exit_from_main_menu(self):
        self.assertEqual(self.run_session(["q"]), 0)

        self.assert_count("Tasks reviewed:", 1)
        self.assert_count("Tasks skipped:", 0)

        self.move_existing.assert_not_called()
        self.move_new.assert_not_called()
        self.priority.assert_not_called()
        self.edit.assert_not_called()
        self.complete.assert_not_called()

    def test_exit_from_submenu(self):
        self.edit.side_effect = TriageExit()

        self.assertEqual(
            self.run_session(["1", "4"]),
            0,
        )

        self.assert_count("Tasks reviewed:", 2)
        self.assert_count("Tasks moved:", 1)
        self.assert_count("Tasks edited:", 0)

    def test_empty_inbox(self):
        self.api.tasks.return_value = []

        self.assertEqual(self.run_session([]), 0)

        self.assertIn(
            "Your inbox has no outstanding tasks.",
            self.output.getvalue(),
        )

    def test_skip_all_tasks(self):
        self.assertEqual(
            self.run_session(["6", "6", "6", "6"]),
            0,
        )

        self.assert_count("Tasks reviewed:", 4)
        self.assert_count("Tasks skipped:", 4)

        self.api.update_task.assert_not_called()
        self.api.move_task.assert_not_called()
        self.api.create_project.assert_not_called()

        self.assertIn(
            "4 outstanding tasks remain",
            self.output.getvalue(),
        )

    def test_api_failure_preserves_previous_counts(self):
        self.move_new.side_effect = LeantimeError(
            "Simulated failure"
        )

        self.assertEqual(
            self.run_session(["1", "2"]),
            1,
        )

        self.assert_count("Tasks reviewed:", 2)
        self.assert_count("Tasks moved:", 1)

        self.assertIn(
            "Simulated failure",
            self.output.getvalue(),
        )

    def test_keyboard_interrupt(self):
        self.assertEqual(
            self.run_session(["1", KeyboardInterrupt()]),
            130,
        )

        self.assert_count("Tasks moved:", 1)

        self.assertIn(
            "Triage interrupted.",
            self.output.getvalue(),
        )

    def test_end_of_input(self):
        self.assertEqual(
            self.run_session([EOFError()]),
            0,
        )

        self.assert_count("Tasks reviewed:", 1)
        self.assert_count("Tasks skipped:", 0)

    def test_failed_remaining_task_count(self):
        self.api.tasks.side_effect = [
            self.tasks,
            LeantimeError("Simulated connection failure"),
        ]

        self.assertEqual(
            self.run_session(["q"]),
            1,
        )

        self.assertIn(
            "Could not retrieve the remaining inbox task count.",
            self.output.getvalue(),
        )

    def test_empty_inbox_after_session(self):
        self.api.tasks.side_effect = [
            [self.tasks[0]],
            [],
        ]

        self.assertEqual(self.run_session(["5", ""]), 0)

        self.assert_count("Tasks completed:", 1)

        self.assertIn(
            "Your inbox has no outstanding tasks.",
            self.output.getvalue(),
        )


    def test_move_completed_task_to_existing_project(self):
        self.assertEqual(
            self.run_session(["5", "1", "q"]),
            0,
        )

        self.complete.assert_called_once_with(
            self.api, self.tasks[0]
        )

        self.move_existing.assert_called_once_with(
            self.api, self.tasks[0]
        )

        self.assert_count("Tasks completed:", 1)
        self.assert_count("Tasks moved:", 1)

    def test_move_completed_task_to_new_project(self):
        self.assertEqual(
            self.run_session(["5", "2", "q"]),
            0,
        )

        self.move_new.assert_called_once_with(
            self.api, self.tasks[0]
        )

        self.assert_count("Tasks completed:", 1)
        self.assert_count("Tasks moved:", 1)

    def test_cancel_completed_task_movement(self):
        self.move_existing.return_value = False

        self.assertEqual(
            self.run_session(["5", "1", "3", "q"]),
            0,
        )

        self.assert_count("Tasks completed:", 1)
        self.assert_count("Tasks moved:", 0)

    def test_exit_after_completion(self):
        self.assertEqual(
            self.run_session(["5", "q"]),
            0,
        )

        self.assert_count("Tasks completed:", 1)
        self.assert_count("Tasks moved:", 0)
        self.assert_count("Tasks reviewed:", 1)

    def test_move_failure_after_completion(self):
        self.move_existing.side_effect = LeantimeError(
            "Simulated movement failure"
        )

        self.assertEqual(
            self.run_session(["5", "1"]),
            1,
        )

        self.assert_count("Tasks completed:", 1)
        self.assert_count("Tasks moved:", 0)


if __name__ == "__main__":
    unittest.main()
