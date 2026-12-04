# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Standalone interactive task editor."""

from .cli import find_task, priority, status

from .triage import (
    TriageExit,
    change_priority,
    edit_task,
    move_to_existing_project,
    move_to_new_project,
)


def change_status(api, task):
    """Select and confirm a workflow status."""

    labels = api.statuses(int(task["projectId"]))

    options = [
        (
            int(key),
            value.get("name") or value.get("label") or str(key),
        )
        for key, value in labels.items()
        if value.get("kanbanCol")
    ]

    if not options:
        print("No selectable statuses are available.")
        return False

    current_id = int(task["status"])

    current_label = next(
        (
            label for key, label in options
            if key == current_id
        ),
        status(task),
    )

    while True:
        print()
        print("Change status")
        print("=============")
        print()
        print(f"Task #{task['id']}: {task['headline']}")
        print(f"Current status: {current_label}")
        print()

        for number, (key, label) in enumerate(options, start=1):
            marker = " (current)" if key == current_id else ""
            print(f"  {number}. {label}{marker}")

        print()
        print("  b. Go back")
        print("  q. Finish editing")
        print()

        while True:
            answer = input("Select a status: ").strip().lower()

            if answer == "b":
                return False

            if answer == "q":
                raise TriageExit()

            try:
                selection = int(answer)
            except ValueError:
                selection = 0

            if 1 <= selection <= len(options):
                new_id, new_label = options[selection - 1]
                break

            print("Please select a status from the list.")

        if new_id == current_id:
            print("The task already has that status.")
            return False

        api.update_task(int(task["id"]), status=new_id)

        print()
        print(f"Status changed from {current_label} to {new_label}.")

        return True



def show_editor(task):
    """Display task information and available editing actions."""

    project = task.get("projectName") or f"#{task['projectId']}"

    due = task.get("dateToFinish")

    if not due or str(due).startswith("0000-00-00"):
        due = "Not set"

    print()
    print("Edit task")
    print("=========")
    print()
    print(f"#{task['id']} {task['headline']}")
    print()
    print(f"Project:  {project}")
    print(f"Priority: {priority(task)}")
    print(f"Status:   {status(task)}")
    print(f"Due date: {due}")
    print()
    print("Description:")
    print(task.get("description") or "Not set")
    print()
    print("  1. Change title")
    print("  2. Change description")
    print("  3. Remove description")
    print("  4. Change priority")
    print("  5. Change status")
    print("  6. Move to an existing project")
    print("  7. Move to a new project")
    print()
    print("  q. Finish editing")
    print()


def run_editor(api, task_id):
    """Interactively edit a single task until the user exits."""

    task = find_task(api, task_id)
    changes = 0

    try:
        while True:
            show_editor(task)

            answer = input("Select an option: ").strip().lower()

            if answer == "q":
                break

            if answer in {"1", "2", "3"}:
                changed = edit_task(api, task, direct_action=answer)

            elif answer == "4":
                changed = change_priority(api, task)

            elif answer == "5":
                changed = change_status(api, task)

            elif answer == "6":
                changed = move_to_existing_project(api, task)

            elif answer == "7":
                changed = move_to_new_project(api, task)

            else:
                print("Please select an option from 1 to 7, or q.")
                continue

            if changed:
                changes += 1

                # Reload the saved task so that its project, status
                # and other information reflect Leantime's state.
                task = find_task(api, task_id)

    except (TriageExit, EOFError):
        pass

    except KeyboardInterrupt:
        print()
        print("Editing interrupted.")
        print("Check Leantime if an operation was in progress.")
        return 130

    print()
    print(f"Finished editing task #{task_id}.")

    if changes:
        print(f"Confirmed changes saved: {changes}")
    else:
        print("No changes made.")

    return 0
