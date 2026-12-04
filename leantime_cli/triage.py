# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Interactive inbox triage for Leantime CLI."""

from requests.exceptions import RequestException

from .leantime_api import LeantimeError
from .task_actions import move_task_to_project

from .cli import (
    completed,
    priority,
    resolve_project,
    resolve_status,
    sort_key,
    status,
)


def load_inbox(api, inbox_query):
    """Retrieve the configured inbox and its outstanding tasks."""

    inbox = resolve_project(api.projects(), inbox_query)

    tasks = [
        task for task in api.tasks(inbox["id"])
        if int(task["projectId"]) == int(inbox["id"])
        and task.get("type") == "task"
        and not completed(task)
    ]

    return inbox, sorted(tasks, key=sort_key)


def show_triage_task(task, position, total):
    """Display the current task and available triage actions."""

    print()
    print("Inbox triage")
    print("============")
    print()
    print(f"Task {position} of {total}")
    print()
    print(f"#{task['id']} {task['headline']}")
    print(f"Priority: {priority(task)}")
    print(f"Status:   {status(task)}")
    print()
    print("Description:")
    print(str(task.get("description") or "").strip() or "Not set")
    print()
    print("  1. Move to an existing project")
    print("  2. Move to a new project")
    print("  3. Change priority")
    print("  4. Edit task")
    print("  5. Complete task")
    print("  6. Skip for now")
    print()
    print("  q. Exit triage")
    print()


def prompt_action():
    """Ask the user to select a triage action."""

    while True:
        answer = input("Select an option: ").strip().lower()

        if answer in {"1", "2", "3", "4", "5", "6", "q"}:
            return answer

        print("Please select an option from 1 to 6, or q to exit.")


class TriageExit(Exception):
    """The user chose to exit interactive triage."""


def select_destination(projects, task):
    """Choose a destination other than the current project."""

    destinations = sorted(
        (
            project for project in projects
            if int(project["id"]) != int(task["projectId"])
        ),
        key=lambda project: project["name"].casefold(),
    )

    print()
    print("Move to an existing project")
    print("===========================")
    print()
    print(f"Task #{task['id']}: {task['headline']}")
    print()

    if not destinations:
        print("There are no other projects available.")
        print("You can create a new project from the task menu.")
        return None

    for number, project in enumerate(destinations, start=1):
        print(
            f"  {number}. {project['name']} "
            f"[#{project['id']}]"
        )

    print()
    print("  b. Go back")
    print("  q. Exit triage")
    print()

    while True:
        answer = input("Select a project: ").strip().lower()

        if answer == "b":
            return None

        if answer == "q":
            raise TriageExit()

        try:
            selection = int(answer)
        except ValueError:
            print("Please select a project from the list.")
            continue

        if 1 <= selection <= len(destinations):
            return destinations[selection - 1]

        print("Please select a project from the list.")


def move_to_existing_project(api, task):
    """Select, confirm and move a task to an existing project."""

    projects = api.projects()

    source = next(
        (
            project["name"]
            for project in projects
            if int(project["id"]) == int(task["projectId"])
        ),
        f"Project #{task['projectId']}",
    )

    while True:
        destination = select_destination(projects, task)

        if destination is None:
            return False

        print()
        print("Confirm task movement")
        print("=====================")
        print()
        print(f"Task: #{task['id']} {task['headline']}")
        print(f"From: {source}")
        print(f"To:   {destination['name']}")
        print()
        print("  y. Confirm and move task")
        print("  b. Choose another project")
        print("  n. Return to current task")
        print("  q. Exit triage")
        print()

        while True:
            answer = input("Select an option: ").strip().lower()

            if answer in {"y", "yes"}:
                moved = move_task_to_project(
                    api, task, destination["id"]
                )

                if moved:
                    print()
                    print(
                        f"Moved task #{task['id']} "
                        f"to {destination['name']}."
                    )

                return moved

            if answer == "b":
                break

            if answer in {"n", "no"}:
                return False

            if answer == "q":
                raise TriageExit()

            print("Please select y, b, n or q.")


def prompt_new_project(projects, task):
    """Collect details for a new destination project."""

    print()
    print("Move to a new project")
    print("=====================")
    print()
    print(f"Task #{task['id']}: {task['headline']}")
    print()
    print("Create a project for this task.")
    print()
    print("  b. Go back")
    print("  q. Exit triage")
    print()

    while True:
        name = input("Project name: ").strip()

        if name.lower() == "b":
            return None

        if name.lower() == "q":
            raise TriageExit()

        if not name:
            print("Please enter a project name.")
            continue

        matches = [
            project for project in projects
            if project["name"].strip().casefold() == name.casefold()
        ]

        if matches:
            print()
            print("A project with that name already exists.")

            if len(matches) > 1:
                print("Multiple projects have this name.")
                print("Use the existing project menu to select one by ID.")
                continue

            existing = matches[0]

            if int(existing["id"]) == int(task["projectId"]):
                print("The task is already in this project.")
                continue

            print()
            print(f"Project: {existing['name']} [#{existing['id']}]")
            print(f"Task:    #{task['id']} {task['headline']}")
            print()

            while True:
                answer = input(
                    "Move this task to the existing project? [y/n]: "
                ).strip().lower()

                if answer in {"y", "yes"}:
                    return {"existing": existing}

                if answer in {"n", "no", "b"}:
                    print()
                    break

                if answer == "q":
                    raise TriageExit()

                print("Please enter y, n or q.")

            continue

        print()
        print("Press Enter to leave the description empty.")
        print("Enter b to change the name or q to exit.")

        while True:
            description = input("Description (optional): ").strip()

            if description.lower() == "b":
                break

            if description.lower() == "q":
                raise TriageExit()

            return {
                "name": name,
                "description": description,
            }


def move_to_new_project(api, task):
    """Create a destination project and move a task after confirmation."""

    projects = api.projects()

    source = next(
        (
            project["name"]
            for project in projects
            if int(project["id"]) == int(task["projectId"])
        ),
        f"Project #{task['projectId']}",
    )

    while True:
        project = prompt_new_project(projects, task)

        if project is None:
            return False

        if "existing" in project:
            destination = project["existing"]

            moved = move_task_to_project(
                api, task, destination["id"]
            )

            if moved:
                print()
                print(
                    f"Moved task #{task['id']} "
                    f"to {destination['name']}."
                )

            return moved

        print()
        print("Confirm project creation and task movement")
        print("==========================================")
        print()
        print(f"Task:        #{task['id']} {task['headline']}")
        print(f"From:        {source}")
        print(f"New project: {project['name']}")
        print(f"Description: {project['description'] or 'Not set'}")
        print()
        print("The following changes will be made:")
        print()
        print(f"  - Create the {project['name']} project.")
        print(f"  - Move task #{task['id']} into the new project.")
        print()
        print("  y. Confirm and continue")
        print("  b. Change project details")
        print("  n. Return to current task")
        print("  q. Exit triage")
        print()

        while True:
            answer = input("Select an option: ").strip().lower()

            if answer in {"y", "yes"}:
                print()
                print("Creating project...", flush=True)

                try:
                    project_id = api.create_project(
                        project["name"],
                        project["description"],
                    )
                except Exception as exc:
                    raise RuntimeError(
                        "Could not confirm project creation. "
                        "Check your Leantime projects before retrying."
                    ) from exc

                print(
                    f"Created project #{project_id}: "
                    f"{project['name']}"
                )

                print("Moving task...", flush=True)

                try:
                    moved = move_task_to_project(
                        api, task, project_id
                    )
                except Exception as exc:
                    raise RuntimeError(
                        f"Project #{project_id} was created, but "
                        "task movement could not be confirmed. "
                        "Check both projects before retrying. "
                        "You can select the newly created project "
                        "as an existing destination."
                    ) from exc

                if moved:
                    print(
                        f"Moved task #{task['id']} "
                        f"to {project['name']}."
                    )

                return moved

            if answer == "b":
                break

            if answer in {"n", "no"}:
                return False

            if answer == "q":
                raise TriageExit()

            print("Please select y, b, n or q.")


def change_priority(api, task):
    """Select and confirm a new priority for the current task."""

    options = sorted(
        (
            (int(key), label)
            for key, label in api.priorities().items()
        ),
        key=lambda option: option[0],
    )

    options.append(("", "Unset"))

    current = task.get("priority")
    current_key = "" if current is None else str(current)

    current_label = next(
        (
            label for key, label in options
            if str(key) == current_key
        ),
        "Unknown",
    )

    while True:
        print()
        print("Change priority")
        print("===============")
        print()
        print(f"Task #{task['id']}: {task['headline']}")
        print(f"Current priority: {current_label}")
        print()

        for number, (key, label) in enumerate(options, start=1):
            marker = (
                " (current)" if str(key) == current_key else ""
            )

            print(f"  {number}. {label}{marker}")

        print()
        print("  b. Go back")
        print("  q. Exit triage")
        print()

        while True:
            answer = input("Select a priority: ").strip().lower()

            if answer == "b":
                return False

            if answer == "q":
                raise TriageExit()

            try:
                selection = int(answer)
            except ValueError:
                print("Please select a priority from the list.")
                continue

            if 1 <= selection <= len(options):
                new_key, new_label = options[selection - 1]
                break

            print("Please select a priority from the list.")

        if str(new_key) == current_key:
            print("The task already has that priority.")
            return False

        api.update_task(
            int(task["id"]),
            priority=new_key,
        )

        task["priority"] = new_key

        print()
        print(f"Priority changed from {current_label} to {new_label}.")

        return True



def edit_task(api, task, direct_action=None):
    """Edit the current task after explicit confirmation."""

    if direct_action not in {None, "1", "2", "3"}:
        raise ValueError("Unknown editing action")

    while True:
        if direct_action is None:
            print()
            print("Edit task")
            print("=========")
            print()
            print(f"Task #{task['id']}")
            print()
            print("Title:")
            print(task["headline"])
            print()
            print("Description:")
            print(task.get("description") or "Not set")
            print()
            print("  1. Change title")
            print("  2. Change description")
            print("  3. Remove description")
            print()
            print("  b. Go back")
            print("  q. Exit triage")
            print()

            answer = input("Select an option: ").strip().lower()

        else:
            answer = direct_action

        if answer == "b":
            return False

        if answer == "q":
            raise TriageExit()

        if answer not in {"1", "2", "3"}:
            print("Please select option 1, 2, 3, b or q.")
            continue

        if answer == "1":
            field = "headline"
            label = "Title"
        else:
            field = "description"
            label = "Description"

        old_value = task.get(field) or ""

        if answer == "3":
            new_value = ""
        else:
            print()
            print("Enter b to go back or q to exit.")

            while True:
                new_value = input(f"New {label.lower()}: ").strip()

                if new_value.lower() == "q":
                    raise TriageExit()

                if new_value.lower() == "b":
                    break

                if not new_value:
                    if field == "description":
                        print(
                            "Use Remove description to clear it."
                        )
                    else:
                        print("Task title cannot be empty.")
                    continue

                break

            if new_value.lower() == "b":
                if direct_action is not None:
                    return False
                continue

        if new_value == old_value:
            print("No changes needed.")
            return False

        print()
        removing_description = field == "description" and not new_value

        if removing_description:
            print("Remove task description")
            print("=======================")
        else:
            print("Confirm task changes")
            print("====================")
        print()
        print(f"Task #{task['id']}")
        print()
        print(f"Current {label.lower()}:")
        print(old_value or "Not set")
        print()
        print(f"New {label.lower()}:")
        print(new_value or "Not set")
        print()
        if removing_description:
            print("WARNING: This will permanently remove the current description.")
            print("This action cannot be undone through Lean CLI.")
            print()
            print("  y. Confirm removal")
        else:
            if field == "description" and old_value.strip():
                print("WARNING: This will replace the existing description.")
                print("The previous description cannot be restored through Lean CLI.")
                print()

            print("  y. Save changes")
        print("  b. Return to edit menu")
        print("  n. Return to current task")
        print("  q. Exit triage")
        print()

        while True:
            answer = input("Select an option: ").strip().lower()

            if answer in {"y", "yes"}:
                api.update_task(
                    int(task["id"]),
                    **{field: new_value},
                )

                task[field] = new_value

                print()
                print(f"{label} updated successfully.")

                return True

            if answer == "b":
                if direct_action is not None:
                    return False
                break

            if answer in {"n", "no"}:
                return False

            if answer == "q":
                raise TriageExit()

            print("Please select y, b, n or q.")


def complete_task(api, task):
    """Complete the current task after explicit confirmation."""

    if completed(task):
        print("This task is already completed.")
        return False

    print()
    print("Complete task")
    print("=============")
    print()
    print(f"#{task['id']} {task['headline']}")
    print()
    print(f"Current status: {status(task)}")
    print("New status:     Done")
    print()
    print("  y. Confirm and complete task")
    print("  b. Return to current task")
    print("  q. Exit triage")
    print()

    while True:
        answer = input("Select an option: ").strip().lower()

        if answer in {"y", "yes"}:
            status_id = resolve_status(
                api,
                int(task["projectId"]),
                "DONE",
            )

            api.update_task(
                int(task["id"]),
                status=status_id,
            )

            task["status"] = status_id
            task["statusType"] = "DONE"
            task["statusLabel"] = "Done"

            print()
            print(f"Completed task #{task['id']}.")

            return True

        if answer == "b":
            return False

        if answer == "q":
            raise TriageExit()

        print("Please select y, b or q.")


def offer_completed_move(api, task):
    """Offer optional movement after successful task completion."""

    while True:
        print()
        print("Would you like to move the completed task?")
        print()
        print("  1. Move to an existing project")
        print("  2. Move to a new project")
        print("  3. Leave in inbox and continue")
        print()
        print("  q. Exit triage")
        print()

        answer = input("Select an option [3]: ").strip().lower()

        if answer in {"", "3"}:
            return False

        if answer == "q":
            raise TriageExit()

        if answer == "1":
            if move_to_existing_project(api, task):
                return True

        elif answer == "2":
            if move_to_new_project(api, task):
                return True

        else:
            print("Please select option 1, 2, 3 or q.")


def show_summary(counts):
    """Display the results of the current triage session."""

    print()
    print("Triage summary")
    print("==============")
    print()

    labels = {
        "reviewed": "Tasks reviewed:",
        "moved": "Tasks moved:",
        "completed": "Tasks completed:",
        "edited": "Tasks edited:",
        "priorities": "Priorities changed:",
        "skipped": "Tasks skipped:",
    }

    for key, label in labels.items():
        print(f"  {label:<20}{counts[key]}")

    print()


def run_triage(api, inbox_query):
    """Work through a snapshot of outstanding inbox tasks."""

    inbox, tasks = load_inbox(api, inbox_query)

    if not tasks:
        print("Your inbox has no outstanding tasks.")
        return 0

    counts = {
        "reviewed": 0,
        "moved": 0,
        "completed": 0,
        "edited": 0,
        "priorities": 0,
        "skipped": 0,
    }

    edited_tasks = set()
    exit_code = 0

    try:
        for position, task in enumerate(tasks, start=1):
            counts["reviewed"] += 1

            while True:
                show_triage_task(task, position, len(tasks))
                action = prompt_action()

                if action == "q":
                    raise TriageExit()

                if action == "1":
                    if move_to_existing_project(api, task):
                        counts["moved"] += 1
                        break

                elif action == "2":
                    if move_to_new_project(api, task):
                        counts["moved"] += 1
                        break

                elif action == "3":
                    if change_priority(api, task):
                        counts["priorities"] += 1

                elif action == "4":
                    if edit_task(api, task):
                        edited_tasks.add(int(task["id"]))
                        counts["edited"] = len(edited_tasks)

                elif action == "5":
                    if complete_task(api, task):
                        counts["completed"] += 1

                        if offer_completed_move(api, task):
                            counts["moved"] += 1

                        break

                elif action == "6":
                    counts["skipped"] += 1
                    print(f"Skipped task #{task['id']}.")
                    break

        print()
        print("Reached the end of your triage queue.")

    except (TriageExit, EOFError):
        print()
        print("Exiting triage.")

    except KeyboardInterrupt:
        print()
        print("Triage interrupted.")
        print("Check Leantime if an operation was in progress.")
        exit_code = 130

    except (LeantimeError, RequestException, ValueError, RuntimeError) as exc:
        print()
        print(f"ERROR: {exc}")
        print("Triage stopped to avoid further unintended changes.")
        print("Check Leantime before retrying.")
        exit_code = 1

    show_summary(counts)

    try:
        _, remaining = load_inbox(api, str(inbox["id"]))
        count = len(remaining)

        if count == 0:
            print("Your inbox has no outstanding tasks.")
        elif count == 1:
            print("1 outstanding task remains in your inbox.")
        else:
            print(f"{count} outstanding tasks remain in your inbox.")

    except (LeantimeError, RequestException, ValueError, RuntimeError):
        print("Could not retrieve the remaining inbox task count.")

        if exit_code == 0:
            exit_code = 1

    except KeyboardInterrupt:
        print()
        print("Remaining inbox task count unavailable.")
        exit_code = 130

    print()
    print("Confirmed changes have been saved.")

    return exit_code
