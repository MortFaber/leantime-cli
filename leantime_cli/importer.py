# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

import argparse
import sys
from pathlib import Path

import yaml
from .leantime_api import Leantime, LeantimeError


def normalise(value):
    return value.strip().casefold()


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("Expected a YAML mapping")

    if set(data) != {"projects"}:
        raise ValueError("Expected a top-level 'projects' field")

    projects = data["projects"]

    if not isinstance(projects, list) or not projects:
        raise ValueError("Expected a non-empty projects list")

    seen_projects = set()

    for project in projects:
        if not isinstance(project, dict):
            raise ValueError("Invalid project entry")

        unknown = set(project) - {
            "name", "description", "tasks"
        }

        if unknown:
            raise ValueError(f"Unknown project fields: {unknown}")

        name = project.get("name")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Project name is required")

        if normalise(name) in seen_projects:
            raise ValueError(f"Duplicate project: {name}")

        seen_projects.add(normalise(name))

        if not isinstance(project.get("description", ""), str):
            raise ValueError(f"Invalid description: {name}")

        tasks = project.get("tasks", [])

        if not isinstance(tasks, list):
            raise ValueError(f"Invalid tasks list: {name}")

        seen_tasks = set()

        for task in tasks:
            if not isinstance(task, dict):
                raise ValueError(f"Invalid task in {name}")

            unknown = set(task) - {
                "title", "description", "priority", "completed"
            }

            if unknown:
                raise ValueError(f"Unknown task fields: {unknown}")

            title = task.get("title")

            if not isinstance(title, str) or not title.strip():
                raise ValueError(f"Task title required in {name}")

            if normalise(title) in seen_tasks:
                raise ValueError(f"Duplicate task: {title}")

            seen_tasks.add(normalise(title))

            if not isinstance(task.get("description", ""), str):
                raise ValueError(f"Invalid description: {title}")

            if not isinstance(task.get("completed", False), bool):
                raise ValueError(f"Invalid completed value: {title}")

            priority = task.get("priority", "unset")

            if not isinstance(priority, str):
                raise ValueError(f"Invalid priority: {title}")

    return projects


def run_import(projects, apply=False):
    api = Leantime()

    priorities = {
        normalise(label): int(key)
        for key, label in api.priorities().items()
    }

    priorities["unset"] = None

    # Validate all priorities before making changes.
    for project in projects:
        for task in project.get("tasks", []):
            priority = normalise(task.get("priority", "unset"))

            if priority not in priorities:
                raise ValueError(
                    f"Unknown priority '{priority}' "
                    f"for task '{task['title']}'"
                )

    existing_projects = {}

    for project in api.projects():
        key = normalise(project["name"])

        if key in existing_projects:
            raise ValueError(
                f"Ambiguous existing project: {project['name']}"
            )

        existing_projects[key] = project

    counts = {
        "projects": 0,
        "tasks": 0,
        "skipped": 0,
    }

    for project in projects:
        name = project["name"].strip()
        existing = existing_projects.get(normalise(name))

        print(f"\nPROJECT: {name}")

        if existing:
            project_id = existing["id"]
            print(f"  Existing project (ID {project_id})")

            existing_tasks = {
                normalise(task["headline"])
                for task in api.tasks(project_id)
                if int(task["projectId"]) == int(project_id)
                and task.get("type") == "task"
            }

        else:
            counts["projects"] += 1
            existing_tasks = set()

            if apply:
                project_id = api.create_project(
                    name,
                    project.get("description", ""),
                )
                print(f"  Created project (ID {project_id})")
            else:
                project_id = None
                print("  Would create project")

        for task in project.get("tasks", []):
            title = task["title"].strip()

            if normalise(title) in existing_tasks:
                counts["skipped"] += 1
                print(f"  SKIP: {title}")
                continue

            priority = normalise(
                task.get("priority", "unset")
            )
            completed = task.get("completed", False)
            status = "Done" if completed else "New"

            counts["tasks"] += 1

            if apply:
                task_id = api.create_task(
                    project_id=project_id,
                    title=title,
                    description=task.get("description", ""),
                    priority=priorities[priority],
                    completed=completed,
                )

                print(f"  CREATED [{task_id}]: {title}")
            else:
                print(
                    f"  CREATE: {title} "
                    f"[{status}, priority={priority}]"
                )

            existing_tasks.add(normalise(title))

    print("\n=== SUMMARY ===")
    print(f"Mode: {'APPLY' if apply else 'PREVIEW'}")
    print(f"New projects: {counts['projects']}")
    print(f"New tasks: {counts['tasks']}")
    print(f"Skipped tasks: {counts['skipped']}")

    if not apply:
        print("\nNo changes made. Use --apply to import.")


def main():
    parser = argparse.ArgumentParser(
        description="Import YAML projects and tasks into Leantime"
    )

    parser.add_argument("file", type=Path)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Create projects and tasks",
    )

    args = parser.parse_args()

    try:
        data = yaml.safe_load(
            args.file.read_text(encoding="utf-8")
        )
        projects = validate(data)
        run_import(projects, args.apply)

    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)

        if args.apply:
            print(
                "Earlier successful changes may remain.",
                file=sys.stderr,
            )

        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
