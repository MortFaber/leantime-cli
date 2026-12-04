# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for interactive inbox configuration."""

import unittest
from unittest.mock import patch

from leantime_cli.setup import (
    SetupCancelled,
    select_inbox,
)


@patch("builtins.print")
class InboxSelectionTests(unittest.TestCase):

    def setUp(self):
        self.projects = [
            {"id": 3, "name": "Inbox"},
            {"id": 1, "name": "My Project"},
            {"id": 2, "name": "Development"},
        ]

    def select(self, answers, projects=None):
        if projects is None:
            projects = self.projects

        with patch("builtins.input", side_effect=answers):
            return select_inbox(projects)

    def test_default_existing_inbox(self, output):
        selected = self.select(["", ""])
        self.assertEqual(selected["id"], 3)

    def test_inbox_first_then_alphabetical(self, output):
        selected = self.select(["1", "2"])
        self.assertEqual(selected["id"], 2)

    def test_select_duplicate_names_by_id(self, output):
        projects = [
            {"id": 3, "name": "Inbox"},
            {"id": 7, "name": "Inbox"},
        ]

        selected = self.select(
            ["1", "", "2"], projects
        )

        self.assertEqual(selected["id"], 7)

    def test_create_custom_project(self, output):
        selected = self.select([
            "2",
            "Quick Tasks",
            "Tasks to review later.",
        ])

        self.assertEqual(
            selected,
            {
                "id": None,
                "name": "Quick Tasks",
                "description": "Tasks to review later.",
            },
        )

    def test_default_new_project_name(self, output):
        projects = [{"id": 1, "name": "My Project"}]

        selected = self.select(["2", "", ""], projects)

        self.assertEqual(
            selected,
            {
                "id": None,
                "name": "Inbox",
                "description": "",
            },
        )

    def test_no_existing_projects(self, output):
        selected = self.select(["1", "", "", ""], [])

        self.assertEqual(
            selected,
            {
                "id": None,
                "name": "Inbox",
                "description": "",
            },
        )

    def test_reject_empty_and_duplicate_names(self, output):
        selected = self.select([
            "2",
            "",
            "INBOX",
            "Quick Tasks",
            "",
        ])

        self.assertEqual(selected["name"], "Quick Tasks")

    def test_retry_invalid_menu_choices(self, output):
        selected = self.select([
            "invalid",
            "99",
            "1",
            "0",
            "99",
            "1",
        ])

        self.assertEqual(selected["id"], 3)

    def test_back_from_existing_projects(self, output):
        selected = self.select([
            "1",
            "b",
            "2",
            "Quick Tasks",
            "",
        ])

        self.assertIsNone(selected["id"])
        self.assertEqual(selected["name"], "Quick Tasks")

    def test_back_from_project_creation(self, output):
        selected = self.select(["2", "b", "1", ""])

        self.assertEqual(selected["id"], 3)

    def test_back_from_description(self, output):
        selected = self.select([
            "2",
            "First Name",
            "b",
            "Second Name",
            "",
        ])

        self.assertEqual(selected["name"], "Second Name")

    def test_confirm_cancellation(self, output):
        with self.assertRaises(SetupCancelled):
            self.select(["q", "y"])

    def test_decline_cancellation(self, output):
        selected = self.select(["q", "", "1", ""])

        self.assertEqual(selected["id"], 3)

    def test_cancel_existing_project_selection(self, output):
        with self.assertRaises(SetupCancelled):
            self.select(["1", "q", "yes"])

    def test_decline_cancellation_during_description(self, output):
        selected = self.select([
            "2",
            "Quick Tasks",
            "q",
            "n",
            "My description",
        ])

        self.assertEqual(selected["name"], "Quick Tasks")
        self.assertEqual(selected["description"], "My description")


if __name__ == "__main__":
    unittest.main()
