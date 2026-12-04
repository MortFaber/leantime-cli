# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for the standalone interactive task editor."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from leantime_cli.editor import change_status, run_editor
from leantime_cli.triage import edit_task, TriageExit


class EditorTests(unittest.TestCase):

    def setUp(self):
        self.api = Mock()

        self.task = {
            "id": 11,
            "projectId": 3,
            "projectName": "Inbox",
            "headline": "Example task",
            "type": "task",
            "priority": 2,
            "status": 3,
            "description": "Example description",
        }

        self.api.tasks.return_value = [self.task]

        self.api.statuses.return_value = {
            "3": {
                "name": "New",
                "statusType": "NEW",
                "kanbanCol": True,
            },
            "4": {
                "name": "In Progress",
                "statusType": "IN_PROGRESS",
                "kanbanCol": True,
            },
            "8": {
                "name": "Finished",
                "statusType": "DONE",
                "kanbanCol": True,
            },
            "-1": {
                "name": "Archived",
                "statusType": "DONE",
                "kanbanCol": False,
            },
        }

        self.api.update_task.return_value = True

        self.output = io.StringIO()
        self.enterContext(redirect_stdout(self.output))

    def test_direct_title_edit(self):
        with patch("builtins.input", side_effect=["New title", "y"]):
            self.assertTrue(
                edit_task(self.api, self.task, direct_action="1")
            )

        self.api.update_task.assert_called_once_with(
            11, headline="New title"
        )

    def test_direct_description_edit(self):
        with patch("builtins.input", side_effect=["New text", "y"]):
            self.assertTrue(
                edit_task(self.api, self.task, direct_action="2")
            )

        self.api.update_task.assert_called_once_with(
            11, description="New text"
        )

    def test_direct_edit_back(self):
        with patch("builtins.input", side_effect=["b"]):
            self.assertFalse(
                edit_task(self.api, self.task, direct_action="1")
            )

        self.api.update_task.assert_not_called()

    def test_direct_edit_back_from_confirmation(self):
        with patch("builtins.input", side_effect=["New title", "b"]):
            self.assertFalse(
                edit_task(self.api, self.task, direct_action="1")
            )

        self.api.update_task.assert_not_called()

    def test_dynamic_status_selection(self):
        with patch("builtins.input", side_effect=["3"]):
            self.assertTrue(change_status(self.api, self.task))

        self.api.update_task.assert_called_once_with(11, status=8)

        output = self.output.getvalue()

        self.assertIn("3. Finished", output)
        self.assertNotIn("4. Archived", output)

    def test_cancel_status_selection(self):
        with patch("builtins.input", side_effect=["b"]):
            self.assertFalse(change_status(self.api, self.task))

        self.api.update_task.assert_not_called()

    def test_select_current_status(self):
        with patch("builtins.input", side_effect=["1"]):
            self.assertFalse(change_status(self.api, self.task))

        self.api.update_task.assert_not_called()

    def test_editor_exit_without_changes(self):
        with patch("builtins.input", side_effect=["q"]):
            self.assertEqual(run_editor(self.api, 11), 0)

        self.api.update_task.assert_not_called()
        self.assertIn("No changes made.", self.output.getvalue())

    def test_editor_reloads_task_after_movement(self):
        moved = {
            **self.task,
            "projectId": 4,
            "projectName": "Infrastructure",
        }

        self.api.tasks.side_effect = [
            [self.task],
            [moved],
        ]

        with patch(
            "leantime_cli.editor.move_to_existing_project",
            return_value=True,
        ) as move:
            with patch(
                "builtins.input", side_effect=["6", "q"]
            ):
                self.assertEqual(run_editor(self.api, 11), 0)

        move.assert_called_once_with(self.api, self.task)

        output = self.output.getvalue()

        self.assertIn("Project:  Inbox", output)
        self.assertIn("Project:  Infrastructure", output)
        self.assertIn("Confirmed changes saved: 1", output)

    def test_exit_from_submenu(self):
        with patch(
            "leantime_cli.editor.change_priority",
            side_effect=TriageExit(),
        ):
            with patch("builtins.input", side_effect=["4"]):
                self.assertEqual(run_editor(self.api, 11), 0)

        self.api.update_task.assert_not_called()


    def test_description_removal_warning(self):
        with patch("builtins.input", side_effect=["y"]):
            self.assertTrue(
                edit_task(self.api, self.task, direct_action="3")
            )

        self.api.update_task.assert_called_once_with(
            11, description=""
        )

        output = self.output.getvalue()

        self.assertIn("Remove task description", output)
        self.assertIn("WARNING:", output)
        self.assertIn("cannot be undone", output)
        self.assertIn("y. Confirm removal", output)

    def test_description_removal_requires_confirmation(self):
        for direct_action, answers in (
            ("3", ["", "n"]),
            (None, ["3", "", "n"]),
        ):
            with self.subTest(direct_action=direct_action):
                with patch("builtins.input", side_effect=answers):
                    self.assertFalse(
                        edit_task(
                            self.api,
                            self.task,
                            direct_action=direct_action,
                        )
                    )

        self.api.update_task.assert_not_called()

        self.assertEqual(
            self.task["description"], "Example description"
        )

    def test_invalid_status_selection(self):
        with patch(
            "builtins.input",
            side_effect=["", "invalid", "99", "2"],
        ):
            self.assertTrue(change_status(self.api, self.task))

        self.api.update_task.assert_called_once_with(
            11, status=4
        )

    def test_exit_status_selection(self):
        with patch("builtins.input", side_effect=["q"]):
            with self.assertRaises(TriageExit):
                change_status(self.api, self.task)

        self.api.update_task.assert_not_called()


    def test_description_replacement_warning(self):
        with patch(
            "builtins.input",
            side_effect=["Replacement description", "n"],
        ):
            self.assertFalse(
                edit_task(self.api, self.task, direct_action="2")
            )

        self.api.update_task.assert_not_called()

        self.assertEqual(
            self.task["description"], "Example description"
        )

        output = self.output.getvalue()

        self.assertIn(
            "This will replace the existing description.",
            output,
        )
        self.assertIn(
            "The previous description cannot be restored",
            output,
        )

    def test_new_description_has_no_destructive_warning(self):
        self.task["description"] = ""

        with patch(
            "builtins.input",
            side_effect=["First description", "y"],
        ):
            self.assertTrue(
                edit_task(self.api, self.task, direct_action="2")
            )

        self.api.update_task.assert_called_once_with(
            11, description="First description"
        )

        self.assertNotIn(
            "WARNING:",
            self.output.getvalue(),
        )


if __name__ == "__main__":
    unittest.main()
