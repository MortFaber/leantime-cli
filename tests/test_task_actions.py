# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for shared task operations."""

import unittest
from unittest.mock import Mock, call

from leantime_cli.leantime_api import LeantimeError
from leantime_cli.task_actions import move_task_to_project


class TaskMovementTests(unittest.TestCase):

    def setUp(self):
        self.api = Mock()

        self.task = {
            "id": 12,
            "projectId": 3,
            "status": 3,
            "headline": "Example task",
        }

        self.status = {
            "statusType": "NEW",
            "name": "New",
        }

        self.api.statuses.side_effect = [
            {"3": dict(self.status)},
            {"3": dict(self.status)},
        ]

    def test_move_to_compatible_project(self):
        self.assertTrue(
            move_task_to_project(self.api, self.task, 4)
        )

        self.api.move_task.assert_called_once_with(12, 4)

        self.assertEqual(
            self.api.statuses.call_args_list,
            [call(3), call(4)],
        )

    def test_same_project_requires_no_changes(self):
        self.assertFalse(
            move_task_to_project(self.api, self.task, "3")
        )

        self.api.statuses.assert_not_called()
        self.api.move_task.assert_not_called()

    def test_incompatible_status_type(self):
        self.api.statuses.side_effect = [
            {"3": dict(self.status)},
            {"3": {"statusType": "DONE", "name": "New"}},
        ]

        with self.assertRaisesRegex(ValueError, "incompatible"):
            move_task_to_project(self.api, self.task, 4)

        self.api.move_task.assert_not_called()

    def test_incompatible_status_name(self):
        self.api.statuses.side_effect = [
            {"3": dict(self.status)},
            {"3": {"statusType": "NEW", "name": "Waiting"}},
        ]

        with self.assertRaisesRegex(ValueError, "incompatible"):
            move_task_to_project(self.api, self.task, 4)

        self.api.move_task.assert_not_called()

    def test_missing_status_prevents_movement(self):
        for source, destination in (
            ({}, {"3": self.status}),
            ({"3": self.status}, {}),
        ):
            with self.subTest(source=source, destination=destination):
                self.api.statuses.side_effect = [
                    source,
                    destination,
                ]

                with self.assertRaisesRegex(ValueError, "incompatible"):
                    move_task_to_project(self.api, self.task, 4)

        self.api.move_task.assert_not_called()

    def test_status_label_fallback(self):
        status = {
            "statusType": "NEW",
            "label": "New",
        }

        self.api.statuses.side_effect = [
            {"3": dict(status)},
            {"3": dict(status)},
        ]

        self.assertTrue(
            move_task_to_project(self.api, self.task, "4")
        )

        self.api.move_task.assert_called_once_with(12, 4)

    def test_api_failure_is_reported(self):
        self.api.move_task.side_effect = LeantimeError(
            "Simulated move failure"
        )

        with self.assertRaisesRegex(
            LeantimeError, "Simulated move failure"
        ):
            move_task_to_project(self.api, self.task, 4)


if __name__ == "__main__":
    unittest.main()
