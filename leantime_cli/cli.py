# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

import argparse
import re
import sys

from .leantime_api import Leantime
from .leantime_config import load_config


PRIORITIES = {
    "1": "Critical",
    "2": "High",
    "3": "Medium",
    "4": "Low",
    "5": "Lowest",
}

STATUS_NAMES = {
    3: "New",
    1: "Blocked",
    4: "In Progress",
    2: "Waiting for Approval",
    0: "Done",
    -1: "Archived",
}


def priority(task):
    return PRIORITIES.get(str(task.get("priority")), "Unset")


def status(task):
    return task.get("statusLabel") or STATUS_NAMES.get(
        int(task["status"]), "Unknown"
    )


def completed(task):
    return task.get("statusType") == "DONE" or status(task).casefold() in {
        "done", "archived"
    }


def sort_key(task):
    value = str(task.get("priority", ""))
    rank = int(value) if value.isdigit() else 99
    return completed(task), rank, task["headline"].casefold()


def show_task(task):
    mark = "✓" if completed(task) else "○"

    print(
        f"  {mark} #{task['id']:<5} "
        f"[{priority(task):<8}] "
        f"{task['headline']} ({status(task)})"
    )


def show_project(project, tasks, include_all=False):
    items = [
        task for task in tasks
        if int(task["projectId"]) == int(project["id"])
        and task.get("type") == "task"
    ]

    done = sum(completed(task) for task in items)
    total = len(items)
    percent = round(done / total * 100) if total else 0

    print(f"\n{project['name']}")
    print("=" * len(project["name"]))
    print(
        f"{done}/{total} completed ({percent}%) | "
        f"{total - done} outstanding\n"
    )

    visible = [
        task for task in items
        if include_all or not completed(task)
    ]

    for task in sorted(visible, key=sort_key):
        show_task(task)

    if not visible:
        print("  No outstanding tasks.")



def inbox_name():
    return load_config()["LEANTIME_INBOX"]


def resolve_project(projects, query):
    query = query.strip()

    if not query:
        raise ValueError("Project name cannot be empty")

    if query.isdecimal():
        matches = [
            p for p in projects
            if str(p["id"]) == query
        ]

        if len(matches) == 1:
            return matches[0]

    exact = [
        p for p in projects
        if p["name"].casefold() == query.casefold()
    ]

    matches = exact or [
        p for p in projects
        if query.casefold() in p["name"].casefold()
    ]

    if not matches:
        raise ValueError(f"No project matching '{query}'")

    if len(matches) > 1:
        names = "\\n".join(
            f"  {p['name']}" for p in matches
        )
        raise ValueError(
            f"Multiple projects match '{query}':\\n{names}"
        )

    return matches[0]


def resolve_priority(api, name):
    if name.casefold() == "unset":
        return ""

    labels = {
        label.casefold(): int(key)
        for key, label in api.priorities().items()
    }

    if name.casefold() not in labels:
        raise ValueError(
            "Unknown priority. Available: "
            + ", ".join(labels)
            + ", unset"
        )

    return labels[name.casefold()]


def resolve_status(api, project_id, status_type):
    labels = api.statuses(project_id)

    for key, value in labels.items():
        if (
            value["statusType"] == status_type
            and value.get("kanbanCol")
        ):
            return int(key)

    raise ValueError(
        f"No suitable {status_type} status found"
    )


def find_task(api, task_id):
    task = next(
        (
            t for t in api.tasks()
            if int(t["id"]) == task_id
            and t.get("type") == "task"
        ),
        None,
    )

    if task is None:
        raise ValueError(f"Task #{task_id} not found")

    return task


def handle_write(api, args):
    if args.command == "add":
        query = args.project or inbox_name()

        project = resolve_project(
            api.projects(), query
        )

        if not args.title.strip():
            raise ValueError("Task title cannot be empty")

        priority_id = None

        if args.priority:
            priority_id = resolve_priority(
                api, args.priority
            )

        task_id = api.create_task(
            project_id=project["id"],
            title=args.title.strip(),
            description=args.description or "",
            priority=priority_id,
        )

        print(f"Created task #{task_id}: {args.title}")
        print(f"Project: {project['name']}")
        print(f"Priority: {args.priority or 'Unset'}")

        return 0

    task = find_task(api, args.id)

    if args.command == "move":
        projects = api.projects()

        destination = resolve_project(
            projects, " ".join(args.destination)
        )

        source_id = int(task["projectId"])
        destination_id = int(destination["id"])

        source = next(
            (
                p["name"] for p in projects
                if int(p["id"]) == source_id
            ),
            f"Project #{source_id}",
        )

        from .task_actions import move_task_to_project

        if not move_task_to_project(api, task, destination_id):
            print(f"Task #{args.id} is already in {source}")
            return 0

        print(f"Moved task #{args.id}: {task['headline']}")
        print(f"From: {source}")
        print(f"To:   {destination['name']}")

        return 0

    if args.command in {"done", "reopen"}:
        target = (
            "DONE" if args.command == "done" else "NEW"
        )

        status_id = resolve_status(
            api, int(task["projectId"]), target
        )

        if int(task["status"]) == status_id:
            print(f"Task #{args.id} already has that status.")
            return 0

        api.update_task(args.id, status=status_id)

        print(
            f"{'Completed' if target == 'DONE' else 'Reopened'} "
            f"#{args.id}: {task['headline']}"
        )

        return 0

    if args.command == "edit":
        fields = {}

        if args.title is not None:
            if not args.title.strip():
                raise ValueError("Task title cannot be empty")

            fields["headline"] = args.title.strip()

        if args.description is not None:
            fields["description"] = args.description

        if args.priority is not None:
            fields["priority"] = resolve_priority(
                api, args.priority
            )

        if not fields:
            raise ValueError("No changes specified")

        api.update_task(args.id, **fields)

        print(f"Updated task #{args.id}: {task['headline']}")

        for key, value in fields.items():
            print(f"  {key}: {value}")

        return 0

    return 1


def report_unexpected_arguments(parser, args, unexpected):
    """Explain unexpected arguments using command-specific hints."""

    message = "unrecognized arguments: " + " ".join(unexpected)

    command = args.command

    if command == "project":
        command += " " + args.project_action

    hints = {
        "add": (
            "If your task title, project name or description contains spaces,",
            'lean add "Review server backups"',
        ),
        "project add": (
            "If your project name or description contains spaces,",
            'lean project add "Home server"',
        ),
        "status": (
            "If your project name contains spaces,",
            'lean status "Home server"',
        ),
        "search": (
            "If your search text contains spaces,",
            'lean search "server backups"',
        ),
        "edit": (
            "If your task title or description contains spaces,",
            'lean edit 17 --title "Review server backups"',
        ),
    }

    if (
        command in hints
        and all(not value.startswith("-") for value in unexpected)
    ):
        hint, example = hints[command]

        message += (
            f"\n\nTip: {hint}"
            "\nenclose it in quotes."
            f"\n\nExample:\n  {example}"
        )

    message += (
        f"\n\nRun {parser.prog} --help for more information."
    )

    parser.error(message)


class CommandHelpFormatter(argparse.RawDescriptionHelpFormatter):
    """Keep command help readable while respecting terminal width."""

    def __init__(self, prog):
        super().__init__(prog, max_help_position=34)


def _main():
    parser = argparse.ArgumentParser(
        prog="lean",
        description=(
            "Leantime CLI - manage your projects and tasks "
            "from the terminal."
        ),
        formatter_class=CommandHelpFormatter,
        epilog="""Getting started:
  lean setup
  lean add "My first task"
  lean inbox
  lean triage

Examples:
  lean project add "Home server"
  lean add "Review backups" -p "Home server" --priority high
  lean status "Home server"
  lean move 17 to "Home server"
  lean done 17

Put names, titles and descriptions containing spaces in quotes.

Run lean COMMAND --help for more information about a command.
""",
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True,
        title="Commands",
        metavar="COMMAND",
    )

    def command(parent, name, description, *examples):
        subparser = parent.add_parser(
            name,
            help=description,
            description=description,
            formatter_class=CommandHelpFormatter,
            epilog=(
                "Examples:\n  " + "\n  ".join(examples)
                if examples else None
            ),
        )

        subparser.set_defaults(_command_parser=subparser)

        return subparser

    command(
        commands, "setup",
        "Connect to Leantime and configure your inbox",
        "lean setup",
    )

    command(
        commands, "projects",
        "List projects and their completion progress",
        "lean projects",
    )

    project_command = command(
        commands, "project",
        "Manage projects",
        'lean project add "Home server"',
        "lean project add --help",
    )

    project_commands = project_command.add_subparsers(
        dest="project_action",
        required=True,
        title="Project commands",
        metavar="ACTION",
    )

    project_add = command(
        project_commands, "add",
        "Create a new project",
        'lean project add "Home server"',
        'lean project add "Home server" -d "Server maintenance"',
    )

    project_add.add_argument(
        "name", metavar="NAME",
        help="Project name (use quotes for multiple words)",
    )
    project_add.add_argument(
        "-d", "--description", metavar="TEXT", default="",
        help="Optional project description",
    )

    project_status = command(
        commands, "status",
        "Show the tasks and progress of a project",
        'lean status "Home server"',
        'lean status "Home server" --all',
    )
    project_status.add_argument(
        "query", metavar="PROJECT",
        help="Full or partial project name",
    )
    project_status.add_argument(
        "--all", action="store_true",
        help="Include completed tasks",
    )

    tasks_command = command(
        commands, "tasks",
        "List tasks across all projects",
        "lean tasks",
        "lean tasks --priority high",
        "lean tasks --all",
    )
    tasks_command.add_argument(
        "--priority",
        help="Filter by priority, for example high or medium",
    )
    tasks_command.add_argument(
        "--all", action="store_true",
        help="Include completed tasks",
    )

    task_command = command(
        commands, "task",
        "View details of an individual task",
        "lean task 17",
    )
    task_command.add_argument(
        "id", metavar="ID", type=int,
        help="Numeric task ID",
    )

    search_command = command(
        commands, "search",
        "Search task titles and descriptions",
        "lean search backups",
        'lean search "server maintenance"',
    )
    search_command.add_argument(
        "query", metavar="QUERY",
        help="Text to search for (use quotes for multiple words)",
    )

    add = command(
        commands, "add",
        "Create a task",
        'lean add "Review backups"',
        'lean add "Review backups" --priority high',
        'lean add "Review backups" -p "Home server"',
        'lean add "Review backups" -d "Check offsite backups"',
    )
    add.add_argument(
        "title", metavar="TITLE",
        help="Task title (use quotes for multiple words)",
    )
    add.add_argument(
        "-p", "--project",
        help="Project name or ID (defaults to your inbox)",
    )
    add.add_argument(
        "--priority",
        help="Task priority, for example high or medium",
    )
    add.add_argument(
        "-d", "--description", metavar="TEXT",
        help="Optional task description",
    )

    move = command(
        commands, "move",
        "Move a task to another project",
        'lean move 17 to "Home server"',
        "lean move 17 to 4",
    )
    move.add_argument(
        "id", metavar="ID", type=int,
        help="Numeric task ID",
    )
    move.add_argument(
        "to", choices=["to"],
        help="The word 'to'",
    )
    move.add_argument(
        "destination", metavar="PROJECT", nargs="+",
        help="Destination project name or ID",
    )

    done = command(
        commands, "done",
        "Mark a task as completed",
        "lean done 17",
    )
    done.add_argument(
        "id", metavar="ID", type=int,
        help="Numeric task ID",
    )

    reopen = command(
        commands, "reopen",
        "Reopen a completed task",
        "lean reopen 17",
    )
    reopen.add_argument(
        "id", metavar="ID", type=int,
        help="Numeric task ID",
    )

    edit = command(
        commands, "edit",
        "Edit a task interactively or change specific fields",
        "lean edit 17",
        'lean edit 17 --title "Review server backups"',
        "lean edit 17 --priority medium",
        "lean edit 17 --priority unset",
        'lean edit 17 -d "Updated description"',
        'lean edit 17 -d ""',
    )
    edit.description = (
        "Edit a task interactively or change specific fields. "
        "Provide only the task ID to open the interactive editor. "
        "Provide editing options to make changes directly."
    )

    edit.add_argument(
        "id", metavar="ID", type=int,
        help="Numeric task ID",
    )
    edit.add_argument(
        "--title",
        help="Replace the task title",
    )
    edit.add_argument(
        "--priority",
        help="Change the priority (use unset to remove it)",
    )
    edit.add_argument(
        "-d", "--description", metavar="TEXT",
        help='Replace the description (use "" to remove it)',
    )

    command(
        commands, "inbox",
        "Show outstanding inbox tasks",
        "lean inbox",
    )

    command(
        commands, "triage",
        "Interactively organise your inbox",
        "lean triage",
    )

    args, unexpected = parser.parse_known_args()

    if unexpected:
        command_parser = getattr(
            args, "_command_parser", parser
        )

        report_unexpected_arguments(
            command_parser, args, unexpected
        )

    if args.command == "setup":
        from .setup import run_setup
        return run_setup()

    api = Leantime()

    if args.command == "triage":
        from .triage import run_triage

        try:
            return run_triage(api, inbox_name())
        except KeyboardInterrupt:
            print("\nTriage interrupted.")
            return 130
        finally:
            api.session.close()

    if args.command == "edit" and all(
        value is None
        for value in (args.title, args.description, args.priority)
    ):
        from .editor import run_editor

        try:
            return run_editor(api, args.id)
        except KeyboardInterrupt:
            print()
            print("Editing interrupted.")
            return 130
        finally:
            api.session.close()

    if args.command in {"add", "done", "reopen", "edit", "move"}:
        return handle_write(api, args)

    if args.command == "project":
        name = args.name.strip()

        if not name:
            raise ValueError("Project name cannot be empty")

        if any(
            p["name"].casefold() == name.casefold()
            for p in api.projects()
        ):
            raise ValueError(f"Project already exists: {name}")

        project_id = api.create_project(
            name, args.description
        )

        print(f"Created project #{project_id}: {name}")
        return 0

    if args.command == "inbox":
        project = resolve_project(
            api.projects(), inbox_name()
        )
        show_project(
            project, api.tasks(project["id"])
        )
        return 0

    projects = api.projects()
    tasks = api.tasks()

    # Exclude milestones from ordinary task listings.
    tasks = [
        task for task in tasks
        if task.get("type") == "task"
    ]

    if args.command == "projects":
        for project in sorted(
            projects, key=lambda p: p["name"].casefold()
        ):
            items = [
                t for t in tasks
                if int(t["projectId"]) == int(project["id"])
            ]

            done = sum(completed(t) for t in items)
            total = len(items)
            percent = round(done / total * 100) if total else 0
            filled = percent // 5
            bar = "█" * filled + "░" * (20 - filled)

            print(
                f"{bar} {percent:>3}% "
                f"({done}/{total}) #{project['id']} {project['name']}"
            )

    elif args.command == "status":
        matches = [
            p for p in projects
            if args.query.casefold() in p["name"].casefold()
        ]

        if not matches:
            print("No matching projects.")
            return 1

        for project in matches:
            show_project(project, tasks, args.all)

    elif args.command == "tasks":
        matches = [
            t for t in tasks
            if args.all or not completed(t)
        ]

        if args.priority:
            matches = [
                t for t in matches
                if priority(t).casefold()
                == args.priority.casefold()
            ]

        for task in sorted(matches, key=sort_key):
            print(f"\n{task.get('projectName', 'Unknown project')}")
            show_task(task)

        print(f"\n{len(matches)} matching tasks.")

    elif args.command == "task":
        task = next(
            (t for t in tasks if int(t["id"]) == args.id),
            None,
        )

        if not task:
            print("Task not found.")
            return 1

        print(f"\n#{task['id']} - {task['headline']}")
        print(f"Project:  {task.get('projectName', '')}")
        print(f"Status:   {status(task)}")
        print(f"Priority: {priority(task)}")
        due = task.get("dateToFinish")

        if not due or str(due).startswith("0000-00-00"):
            due = "Not set"

        print(f"Due date: {due}")

        description = re.sub(
            r"<[^>]+>", "", task.get("description") or ""
        )

        print(f"\n{description or 'No description.'}")

    elif args.command == "search":
        query = args.query.casefold()

        matches = [
            t for t in tasks
            if query in (
                t["headline"] + " " + (t.get("description") or "")
            ).casefold()
        ]

        for task in sorted(matches, key=sort_key):
            print(f"\n{task.get('projectName', 'Unknown project')}")
            show_task(task)

        print(f"\n{len(matches)} matching tasks.")

    return 0


def main():
    try:
        return _main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
