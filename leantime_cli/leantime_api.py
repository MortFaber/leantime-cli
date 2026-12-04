# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

import itertools
import time
from email.utils import parsedate_to_datetime

import requests

from .leantime_config import load_config


class LeantimeError(Exception):
    pass


class Leantime:
    def __init__(self, config=None):
        if config is None:
            config = load_config()

        self.url = config["LEANTIME_URL"].rstrip("/") + "/api/jsonrpc"
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {config['LEANTIME_PAT']}",
            "Content-Type": "application/json",
        })
        self.ids = itertools.count(1)
        self.last_request = 0.0
        self.request_interval = 1.0
        self.max_retries = 5

    def rpc(self, method, params=None):
        request_id = next(self.ids)

        payload = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": f"leantime.rpc.{method}",
            "params": params if params is not None else {},
        }

        for attempt in range(self.max_retries + 1):
            elapsed = time.monotonic() - self.last_request

            if elapsed < self.request_interval:
                time.sleep(self.request_interval - elapsed)

            self.last_request = time.monotonic()

            response = self.session.post(
                self.url,
                json=payload,
                timeout=30,
            )

            if response.status_code != 429:
                break

            if attempt == self.max_retries:
                break

            retry_after = response.headers.get("Retry-After")
            delay = min(60 * (2 ** attempt), 300)

            if retry_after:
                try:
                    delay = max(1, float(retry_after))
                except ValueError:
                    try:
                        delay = max(
                            1,
                            parsedate_to_datetime(retry_after).timestamp()
                            - time.time(),
                        )
                    except (ValueError, TypeError, OverflowError):
                        pass

            print(
                f"Rate limit reached. Waiting {delay:.0f}s "
                f"(retry {attempt + 1}/{self.max_retries})...",
                flush=True,
            )

            time.sleep(delay)

        response.raise_for_status()
        data = response.json()

        if "error" in data:
            raise LeantimeError(f"{method}: {data['error']}")

        if data.get("id") != request_id or "result" not in data:
            raise LeantimeError(f"Unexpected response: {data}")

        return data["result"]

    def projects(self):
        result = self.rpc("projects.getAllProjects")
        if not isinstance(result, list):
            raise LeantimeError("Could not retrieve projects")
        return result

    def tasks(self, project_id=None):
        filters = {}

        if project_id is not None:
            filters["currentProject"] = project_id

        result = self.rpc(
            "tickets.getAll",
            {"searchCriteria": filters},
        )

        if not isinstance(result, list):
            raise LeantimeError("Could not retrieve tasks")

        return result

    def priorities(self):
        return self.rpc("tickets.getPriorityLabels")

    def statuses(self, project_id=None):
        params = {}

        if project_id is not None:
            params["projectId"] = project_id

        return self.rpc("tickets.getStatusLabels", params)

    def create_project(self, name, description=""):
        result = self.rpc("projects.addProject", {
            "values": {
                "name": name,
                "details": description,
                "clientId": 0,
            }
        })

        if type(result) is not int or result <= 0:
            raise LeantimeError(f"Project creation failed: {result}")

        return result

    def create_task(
        self,
        project_id,
        title,
        description="",
        priority=None,
        completed=False,
    ):
        values = {
            "headline": title,
            "description": description,
            "projectId": project_id,
            "type": "task",
        }

        if priority is not None:
            values["priority"] = priority

        if completed:
            statuses = self.statuses(project_id)

            done = next(
                (
                    int(key)
                    for key, value in statuses.items()
                    if value["statusType"] == "DONE"
                    and value.get("kanbanCol")
                ),
                None,
            )

            if done is None:
                raise LeantimeError("No suitable Done status found")

            values["status"] = done

        result = self.rpc("tickets.addTicket", {"values": values})

        if type(result) is not int or result <= 0:
            raise LeantimeError(f"Task creation failed: {result}")

        return result

    def move_task(self, task_id, project_id):
        result = self.rpc(
            "tickets.moveTicket",
            {
                "id": int(task_id),
                "projectId": int(project_id),
            },
        )

        if result is not True:
            raise LeantimeError(f"Task move failed: {result}")

        return result

    def update_task(self, task_id, **fields):
        result = self.rpc(
            "tickets.updateTicket",
            {"values": {"id": task_id, **fields}},
        )

        if result is not True:
            raise LeantimeError(f"Task update failed: {result}")

        return result
