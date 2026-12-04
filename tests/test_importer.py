# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for import previews, application and recovery."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch, call

import yaml

from leantime_cli.importer import run_import, main
from leantime_cli.leantime_api import LeantimeError


class ImportTests(unittest.TestCase):

    def setUp(self):
        client = self.enterContext(
            patch("leantime_cli.importer.Leantime")
        )

        self.client = client
        self.api = client.return_value

        self.api.priorities.return_value = {
            "1": "Critical",
            "2": "High",
            "3": "Medium",
            "4": "Low",
            "5": "Lowest",
        }

        self.api.projects.return_value = []
        self.api.tasks.return_value = []
        self.api.create_project.return_value = 8
        self.api.create_task.return_value = 12

        self.stdout = io.StringIO()
        self.stderr = io.StringIO()

        self.enterContext(redirect_stdout(self.stdout))
        self.enterContext(redirect_stderr(self.stderr))

        directory = self.enterContext(
            tempfile.TemporaryDirectory()
        )

        self.file = Path(directory) / "import.yaml"

    def assert_no_writes(self):
        self.api.create_project.assert_not_called()
        self.api.create_task.assert_not_called()
        self.api.update_task.assert_not_called()
        self.api.move_task.assert_not_called()

    def run_main(self, projects, apply=False):
        self.file.write_text(
            yaml.safe_dump({"projects": projects}),
            encoding="utf-8",
        )

        args = ["lean-import", str(self.file)]

        if apply:
            args.append("--apply")

        with patch("sys.argv", args):
            return main()

    def test_preview_new_project(self):
        projects = [
            {
                "name": "Example project",
                "tasks": [
                    {
                        "title": "Completed task",
                        "priority": "high",
                        "completed": True,
                    },
                    {"title": "Outstanding task"},
                ],
            },
        ]

        run_import(projects)

        self.assert_no_writes()
        self.api.tasks.assert_not_called()

        output = self.stdout.getvalue()

        self.assertIn("Would create project", output)
        self.assertIn("Completed task [Done, priority=high]", output)
        self.assertIn("Outstanding task [New, priority=unset]", output)
        self.assertIn("Mode: PREVIEW", output)
        self.assertIn("New projects: 1", output)
        self.assertIn("New tasks: 2", output)
        self.assertIn("Skipped tasks: 0", output)
        self.assertIn("No changes made", output)

    def test_preview_existing_project(self):
        self.api.projects.return_value = [
            {"id": 3, "name": "Example project"},
        ]

        self.api.tasks.return_value = [
            {
                "projectId": 3,
                "headline": "Existing task",
                "type": "task",
                "status": 0,
            },
        ]

        run_import([
            {
                "name": "EXAMPLE PROJECT",
                "tasks": [
                    {"title": " existing task "},
                    {"title": "New task"},
                ],
            },
        ])

        self.assert_no_writes()
        self.api.tasks.assert_called_once_with(3)

        output = self.stdout.getvalue()

        self.assertIn("Existing project (ID 3)", output)
        self.assertIn("SKIP: existing task", output)
        self.assertIn("New projects: 0", output)
        self.assertIn("New tasks: 1", output)
        self.assertIn("Skipped tasks: 1", output)

    def test_apply_creates_project_and_tasks(self):
        run_import([
            {
                "name": "  Example project  ",
                "description": "Project description",
                "tasks": [
                    {
                        "title": "  Completed task  ",
                        "description": "Task description",
                        "priority": " HIGH ",
                        "completed": True,
                    },
                    {"title": "Outstanding task"},
                ],
            },
        ], apply=True)

        self.api.create_project.assert_called_once_with(
            "Example project",
            "Project description",
        )

        self.assertEqual(
            self.api.create_task.call_args_list,
            [
                call(
                    project_id=8,
                    title="Completed task",
                    description="Task description",
                    priority=2,
                    completed=True,
                ),
                call(
                    project_id=8,
                    title="Outstanding task",
                    description="",
                    priority=None,
                    completed=False,
                ),
            ],
        )

        output = self.stdout.getvalue()

        self.assertIn("Mode: APPLY", output)
        self.assertIn("New projects: 1", output)
        self.assertIn("New tasks: 2", output)

    def test_existing_tasks_and_project_filtering(self):
        self.api.projects.return_value = [
            {"id": 3, "name": "Example project"},
        ]

        self.api.tasks.return_value = [
            {
                "projectId": "3",
                "headline": "Already completed",
                "type": "task",
                "status": 0,
            },
            {
                "projectId": "99",
                "headline": "Another project task",
                "type": "task",
            },
            {
                "projectId": "3",
                "headline": "Example milestone",
                "type": "milestone",
            },
        ]

        run_import([
            {
                "name": "example project",
                "tasks": [
                    {"title": "ALREADY COMPLETED"},
                    {"title": "Another project task"},
                    {"title": "Example milestone"},
                ],
            },
        ], apply=True)

        self.api.create_project.assert_not_called()
        self.api.update_task.assert_not_called()

        titles = [
            request.kwargs["title"]
            for request in self.api.create_task.call_args_list
        ]

        self.assertEqual(
            titles,
            ["Another project task", "Example milestone"],
        )

        self.assertIn(
            "Skipped tasks: 1",
            self.stdout.getvalue(),
        )

    def test_unknown_priority_prevents_all_writes(self):
        projects = [
            {
                "name": "Valid project",
                "tasks": [{"title": "Valid task"}],
            },
            {
                "name": "Invalid project",
                "tasks": [
                    {
                        "title": "Invalid task",
                        "priority": "extremely urgent",
                    },
                ],
            },
        ]

        for apply in (False, True):
            with self.subTest(apply=apply):
                with self.assertRaisesRegex(
                    ValueError, "Unknown priority"
                ):
                    run_import(projects, apply=apply)

        self.assert_no_writes()
        self.api.projects.assert_not_called()

    def test_ambiguous_existing_projects_prevent_writes(self):
        self.api.projects.return_value = [
            {"id": 3, "name": "Inbox"},
            {"id": 7, "name": " INBOX "},
        ]

        with self.assertRaisesRegex(
            ValueError, "Ambiguous existing project"
        ):
            run_import(
                [{"name": "Unrelated project"}],
                apply=True,
            )

        self.assert_no_writes()

    def test_interrupted_import_can_resume(self):
        existing_projects = []
        existing_tasks = []
        fail_once = True

        self.api.projects.side_effect = (
            lambda: list(existing_projects)
        )

        self.api.tasks.side_effect = (
            lambda project_id: list(existing_tasks)
        )

        def create_project(name, description):
            existing_projects.append({
                "id": 8,
                "name": name,
            })
            return 8

        def create_task(**fields):
            nonlocal fail_once

            if fields["title"] == "Second task" and fail_once:
                fail_once = False
                raise LeantimeError("Simulated import failure")

            existing_tasks.append({
                "projectId": fields["project_id"],
                "headline": fields["title"],
                "type": "task",
            })

            return 11 + len(existing_tasks)

        self.api.create_project.side_effect = create_project
        self.api.create_task.side_effect = create_task

        projects = [
            {
                "name": "Recovery test",
                "tasks": [
                    {"title": "First task"},
                    {"title": "Second task"},
                ],
            },
        ]

        # The first import creates a project and one task,
        # then fails while creating the second task.
        self.assertEqual(
            self.run_main(projects, apply=True),
            1,
        )

        self.assertEqual(len(existing_projects), 1)
        self.assertEqual(len(existing_tasks), 1)

        errors = self.stderr.getvalue()

        self.assertIn("Simulated import failure", errors)
        self.assertIn(
            "Earlier successful changes may remain.",
            errors,
        )

        # Retry using the same import file.
        self.stdout.truncate(0)
        self.stdout.seek(0)

        self.assertEqual(
            self.run_main(projects, apply=True),
            0,
        )

        self.assertEqual(len(existing_projects), 1)
        self.assertEqual(len(existing_tasks), 2)

        self.api.create_project.assert_called_once()

        titles = [
            request.kwargs["title"]
            for request in self.api.create_task.call_args_list
        ]

        self.assertEqual(
            titles,
            ["First task", "Second task", "Second task"],
        )

        output = self.stdout.getvalue()

        self.assertIn("SKIP: First task", output)
        self.assertIn("New projects: 0", output)
        self.assertIn("New tasks: 1", output)
        self.assertIn("Skipped tasks: 1", output)

    def test_invalid_yaml_does_not_connect(self):
        for content in (
            "projects: [",
            "projects: []",
        ):
            with self.subTest(content=content):
                self.file.write_text(
                    content,
                    encoding="utf-8",
                )

                with patch(
                    "sys.argv",
                    ["lean-import", str(self.file)],
                ):
                    self.assertEqual(main(), 1)

        self.client.assert_not_called()
        self.assert_no_writes()

    def test_main_defaults_to_preview(self):
        self.assertEqual(
            self.run_main([
                {
                    "name": "Example project",
                    "tasks": [{"title": "Example task"}],
                },
            ]),
            0,
        )

        self.assert_no_writes()

        self.assertIn(
            "Mode: PREVIEW",
            self.stdout.getvalue(),
        )

    def test_preview_failure_does_not_warn_about_writes(self):
        self.api.projects.side_effect = LeantimeError(
            "Simulated API failure"
        )

        self.assertEqual(
            self.run_main([{"name": "Example project"}]),
            1,
        )

        self.assert_no_writes()

        errors = self.stderr.getvalue()

        self.assertIn("Simulated API failure", errors)
        self.assertNotIn(
            "Earlier successful changes may remain.",
            errors,
        )


if __name__ == "__main__":
    unittest.main()
