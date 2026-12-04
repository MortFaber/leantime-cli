# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for standalone interactive editor integration."""

import io
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from leantime_cli.cli import main
from leantime_cli.leantime_api import LeantimeError


class CLIEditorTests(unittest.TestCase):

    def setUp(self):
        self.client = self.enterContext(
            patch("leantime_cli.cli.Leantime")
        )

        self.api = self.client.return_value

        self.editor = self.enterContext(
            patch(
                "leantime_cli.editor.run_editor",
                return_value=0,
            )
        )

        self.api.tasks.return_value = [
            {
                "id": 11,
                "projectId": 3,
                "headline": "Example task",
                "type": "task",
                "priority": 2,
                "status": 3,
            },
        ]

        self.api.priorities.return_value = {
            "2": "High",
            "3": "Medium",
        }

        self.api.update_task.return_value = True

        self.stdout = io.StringIO()
        self.stderr = io.StringIO()

        self.enterContext(redirect_stdout(self.stdout))
        self.enterContext(redirect_stderr(self.stderr))

    def run_cli(self, *args):
        with patch("sys.argv", ["lean", *args]):
            return main()

    def test_interactive_editor_dispatch(self):
        for code in (0, 1, 130):
            with self.subTest(code=code):
                self.editor.return_value = code

                self.assertEqual(
                    self.run_cli("edit", "11"), code
                )

        self.editor.assert_called_with(self.api, 11)
        self.assertEqual(self.editor.call_count, 3)
        self.assertEqual(self.api.session.close.call_count, 3)

        self.api.update_task.assert_not_called()

    def test_direct_priority_change(self):
        self.assertEqual(
            self.run_cli("edit", "11", "--priority", "medium"),
            0,
        )

        self.editor.assert_not_called()

        self.api.update_task.assert_called_once_with(
            11, priority=3
        )

    def test_direct_multiple_field_changes(self):
        self.assertEqual(
            self.run_cli(
                "edit", "11",
                "--title", "Updated title",
                "--priority", "medium",
                "-d", "Updated description",
            ),
            0,
        )

        self.editor.assert_not_called()

        self.api.update_task.assert_called_once_with(
            11,
            headline="Updated title",
            description="Updated description",
            priority=3,
        )

    def test_empty_description_remains_direct_edit(self):
        self.assertEqual(
            self.run_cli("edit", "11", "-d", ""),
            0,
        )

        self.editor.assert_not_called()

        self.api.update_task.assert_called_once_with(
            11, description=""
        )

    def test_empty_title_rejected(self):
        self.assertEqual(
            self.run_cli("edit", "11", "--title", ""),
            1,
        )

        self.editor.assert_not_called()
        self.api.update_task.assert_not_called()

        self.assertIn(
            "Task title cannot be empty",
            self.stderr.getvalue(),
        )

    def test_editor_failure_closes_connection(self):
        self.editor.side_effect = LeantimeError(
            "Simulated editor failure"
        )

        self.assertEqual(self.run_cli("edit", "11"), 1)

        self.api.session.close.assert_called_once()

        self.assertIn(
            "Simulated editor failure",
            self.stderr.getvalue(),
        )

    def test_editor_interrupt_closes_connection(self):
        self.editor.side_effect = KeyboardInterrupt()

        self.assertEqual(self.run_cli("edit", "11"), 130)

        self.api.session.close.assert_called_once()

        self.assertIn(
            "Editing interrupted.",
            self.stdout.getvalue(),
        )

    def test_help_explains_interactive_editing(self):
        with self.assertRaises(SystemExit) as result:
            self.run_cli("edit", "--help")

        self.assertEqual(result.exception.code, 0)

        output = " ".join(self.stdout.getvalue().split())

        self.assertIn("interactive editor", output)
        self.assertIn("lean edit 17", output)
        self.assertIn("lean edit 17 --priority medium", output)

        self.client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
