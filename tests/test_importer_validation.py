# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for YAML import validation."""

import unittest

from leantime_cli.importer import normalise, validate


class ImportValidationTests(unittest.TestCase):

    def project_data(self, **fields):
        return {
            "projects": [
                {"name": "Example project", **fields}
            ]
        }

    def task_data(self, **fields):
        return self.project_data(
            tasks=[{"title": "Example task", **fields}]
        )

    def test_minimal_project(self):
        data = self.project_data()

        self.assertEqual(
            validate(data),
            [{"name": "Example project"}],
        )

    def test_complete_project(self):
        data = self.project_data(
            description="Example description",
            tasks=[
                {
                    "title": "Completed task",
                    "description": "Already finished",
                    "priority": "high",
                    "completed": True,
                },
                {
                    "title": "Outstanding task",
                    "priority": "medium",
                    "completed": False,
                },
            ],
        )

        self.assertEqual(validate(data), data["projects"])

    def test_same_task_title_in_different_projects(self):
        data = {
            "projects": [
                {
                    "name": "First project",
                    "tasks": [{"title": "Review progress"}],
                },
                {
                    "name": "Second project",
                    "tasks": [{"title": "Review progress"}],
                },
            ],
        }

        self.assertEqual(validate(data), data["projects"])

    def test_invalid_root(self):
        for data in (None, [], "invalid", 42, True):
            with self.subTest(data=data):
                with self.assertRaisesRegex(
                    ValueError, "Expected a YAML mapping"
                ):
                    validate(data)

    def test_invalid_top_level_fields(self):
        for data in (
            {},
            {"tasks": []},
            {"projects": [], "unknown": True},
        ):
            with self.subTest(data=data):
                with self.assertRaisesRegex(
                    ValueError, "top-level"
                ):
                    validate(data)

    def test_invalid_projects_list(self):
        for projects in (None, [], {}, "invalid", True):
            with self.subTest(projects=projects):
                with self.assertRaisesRegex(
                    ValueError, "non-empty projects list"
                ):
                    validate({"projects": projects})

    def test_invalid_project_entry(self):
        for project in (None, [], "invalid", 42):
            with self.subTest(project=project):
                with self.assertRaisesRegex(
                    ValueError, "Invalid project entry"
                ):
                    validate({"projects": [project]})

    def test_unknown_project_fields(self):
        with self.assertRaisesRegex(
            ValueError, "Unknown project fields"
        ):
            validate(self.project_data(unknown=True))

    def test_invalid_project_name(self):
        for name in (None, "", "   ", 123, True):
            with self.subTest(name=name):
                with self.assertRaisesRegex(
                    ValueError, "Project name is required"
                ):
                    validate(self.project_data(name=name))

        with self.assertRaisesRegex(
            ValueError, "Project name is required"
        ):
            validate({"projects": [{}]})

    def test_duplicate_project_names(self):
        data = {
            "projects": [
                {"name": "Example project"},
                {"name": "  EXAMPLE PROJECT  "},
            ]
        }

        with self.assertRaisesRegex(
            ValueError, "Duplicate project"
        ):
            validate(data)

    def test_invalid_project_field_types(self):
        for value in (None, 123, True, [], {}):
            with self.subTest(description=value):
                with self.assertRaisesRegex(
                    ValueError, "Invalid description"
                ):
                    validate(
                        self.project_data(description=value)
                    )

        for value in (None, "invalid", 123, True, {}):
            with self.subTest(tasks=value):
                with self.assertRaisesRegex(
                    ValueError, "Invalid tasks list"
                ):
                    validate(self.project_data(tasks=value))

    def test_invalid_task_entries(self):
        for task in (None, "invalid", 123, []):
            with self.subTest(task=task):
                with self.assertRaisesRegex(
                    ValueError, "Invalid task"
                ):
                    validate(self.project_data(tasks=[task]))

        with self.assertRaisesRegex(
            ValueError, "Unknown task fields"
        ):
            validate(self.task_data(unknown=True))

    def test_invalid_task_title(self):
        for title in (None, "", "   ", 123, True):
            with self.subTest(title=title):
                with self.assertRaisesRegex(
                    ValueError, "Task title required"
                ):
                    validate(self.task_data(title=title))

        with self.assertRaisesRegex(
            ValueError, "Task title required"
        ):
            validate(self.project_data(tasks=[{}]))

    def test_duplicate_task_titles(self):
        data = self.project_data(
            tasks=[
                {"title": "Review progress"},
                {"title": "  REVIEW PROGRESS  "},
            ],
        )

        with self.assertRaisesRegex(
            ValueError, "Duplicate task"
        ):
            validate(data)

    def test_invalid_task_field_types(self):
        fields = {
            "description": "Invalid description",
            "completed": "Invalid completed value",
            "priority": "Invalid priority",
        }

        invalid_values = {
            "description": [None, 123, True, [], {}],
            "completed": [None, 0, 1, "true", [], {}],
            "priority": [None, 123, True, [], {}],
        }

        for field, message in fields.items():
            for value in invalid_values[field]:
                with self.subTest(field=field, value=value):
                    with self.assertRaisesRegex(
                        ValueError, message
                    ):
                        validate(
                            self.task_data(**{field: value})
                        )

    def test_normalisation(self):
        self.assertEqual(
            normalise("  EXAMPLE Project  "),
            "example project",
        )

        self.assertEqual(
            normalise("Straße"),
            normalise("STRASSE"),
        )


if __name__ == "__main__":
    unittest.main()
