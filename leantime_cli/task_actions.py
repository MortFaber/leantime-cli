# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Shared task operations for CLI commands and interactive menus."""


def move_task_to_project(api, task, destination_id):
    """Move a task while preserving its existing status.

    Return True when moved, or False if already in the destination.
    """

    source_id = int(task["projectId"])
    destination_id = int(destination_id)

    if source_id == destination_id:
        return False

    source_statuses = api.statuses(source_id)
    target_statuses = api.statuses(destination_id)

    current_status = str(task["status"])
    old_status = source_statuses.get(current_status)
    new_status = target_statuses.get(current_status)

    if (
        not old_status
        or not new_status
        or old_status.get("statusType") != new_status.get("statusType")
        or old_status.get("name", old_status.get("label"))
        != new_status.get("name", new_status.get("label"))
    ):
        raise ValueError(
            "Task status is incompatible with the destination project"
        )

    api.move_task(int(task["id"]), destination_id)

    return True
