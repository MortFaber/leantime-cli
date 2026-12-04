# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for Leantime API communication and methods."""

import json
import unittest
from unittest.mock import patch, call

import requests

from leantime_cli.leantime_api import Leantime, LeantimeError


class APITestCase(unittest.TestCase):

    def setUp(self):
        self.api = Leantime(config={
            "LEANTIME_URL": "https://example.invalid",
            "LEANTIME_PAT": "test-token",
        })

        self.addCleanup(self.api.session.close)

        # Disable request pacing for ordinary API tests.
        self.api.request_interval = 0

    def start_patch(self, target, attribute):
        patcher = patch.object(target, attribute)
        self.addCleanup(patcher.stop)
        return patcher.start()


class RPCCommunicationTests(APITestCase):

    def setUp(self):
        super().setUp()

        self.post = self.start_patch(
            self.api.session,
            "post",
        )

    def response(self, data, status=200):
        response = requests.Response()
        response.status_code = status
        response.url = self.api.url
        response.encoding = "utf-8"
        response._content = json.dumps(data).encode("utf-8")
        return response

    def test_request_format(self):
        self.post.return_value = self.response({
            "jsonrpc": "2.0",
            "id": 1,
            "result": ["example"],
        })

        result = self.api.rpc(
            "example.method",
            {"projectId": 3},
        )

        self.assertEqual(result, ["example"])

        self.post.assert_called_once_with(
            "https://example.invalid/api/jsonrpc",
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "leantime.rpc.example.method",
                "params": {"projectId": 3},
            },
            timeout=30,
        )

    def test_default_parameters(self):
        self.post.return_value = self.response({
            "id": 1,
            "result": [],
        })

        self.api.rpc("projects.getAllProjects")

        payload = self.post.call_args.kwargs["json"]

        self.assertEqual(payload["params"], {})

    def test_sequential_request_ids(self):
        self.post.side_effect = [
            self.response({"id": 1, "result": []}),
            self.response({"id": 2, "result": []}),
        ]

        self.api.rpc("example.first")
        self.api.rpc("example.second")

        identifiers = [
            request.kwargs["json"]["id"]
            for request in self.post.call_args_list
        ]

        self.assertEqual(identifiers, [1, 2])

    def test_rpc_error(self):
        self.post.return_value = self.response({
            "id": 1,
            "error": {
                "code": -32601,
                "message": "Method not found",
            },
        })

        with self.assertRaisesRegex(
            LeantimeError, "Method not found"
        ):
            self.api.rpc("example.invalid")

    def test_mismatched_response_id(self):
        self.post.return_value = self.response({
            "id": 99,
            "result": [],
        })

        with self.assertRaisesRegex(
            LeantimeError, "Unexpected response"
        ):
            self.api.rpc("example.method")

    def test_missing_result(self):
        self.post.return_value = self.response({
            "id": 1,
        })

        with self.assertRaisesRegex(
            LeantimeError, "Unexpected response"
        ):
            self.api.rpc("example.method")

    def test_http_error_is_not_retried(self):
        self.post.return_value = self.response(
            {"message": "Server error"},
            status=500,
        )

        with self.assertRaises(requests.HTTPError):
            self.api.rpc("example.method")

        self.post.assert_called_once()

    def test_timeout_is_not_retried(self):
        self.post.side_effect = requests.Timeout()

        with self.assertRaises(requests.Timeout):
            self.api.rpc("projects.addProject")

        self.post.assert_called_once()

    def test_invalid_json_response(self):
        response = self.response({})
        response._content = b"<html>Unexpected page</html>"

        self.post.return_value = response

        with self.assertRaises(
            requests.exceptions.JSONDecodeError
        ):
            self.api.rpc("example.method")


class APIMethodTests(APITestCase):

    def setUp(self):
        super().setUp()

        self.rpc = self.start_patch(self.api, "rpc")

    def test_retrieve_projects(self):
        projects = [{"id": 3, "name": "Inbox"}]
        self.rpc.return_value = projects

        self.assertEqual(self.api.projects(), projects)

        self.rpc.assert_called_once_with(
            "projects.getAllProjects"
        )

    def test_retrieve_tasks_with_optional_project(self):
        self.rpc.return_value = []

        self.api.tasks()
        self.api.tasks(project_id=3)

        self.assertEqual(
            self.rpc.call_args_list,
            [
                call(
                    "tickets.getAll",
                    {"searchCriteria": {}},
                ),
                call(
                    "tickets.getAll",
                    {"searchCriteria": {"currentProject": 3}},
                ),
            ],
        )

    def test_retrieve_priority_and_status_labels(self):
        self.rpc.return_value = {"example": "label"}

        self.api.priorities()
        self.api.statuses()
        self.api.statuses(project_id=3)

        self.assertEqual(
            self.rpc.call_args_list,
            [
                call("tickets.getPriorityLabels"),
                call("tickets.getStatusLabels", {}),
                call(
                    "tickets.getStatusLabels",
                    {"projectId": 3},
                ),
            ],
        )

    def test_reject_invalid_project_and_task_lists(self):
        for method in (self.api.projects, self.api.tasks):
            for result in (None, False, {}, "invalid"):
                with self.subTest(
                    method=method.__name__,
                    result=result,
                ):
                    self.rpc.return_value = result

                    with self.assertRaises(LeantimeError):
                        method()

    def test_create_project(self):
        self.rpc.return_value = 8

        result = self.api.create_project(
            "Quick Tasks",
            "Tasks to review later.",
        )

        self.assertEqual(result, 8)

        self.rpc.assert_called_once_with(
            "projects.addProject",
            {
                "values": {
                    "name": "Quick Tasks",
                    "details": "Tasks to review later.",
                    "clientId": 0,
                },
            },
        )

    def test_reject_invalid_creation_results(self):
        operations = (
            lambda: self.api.create_project("Example"),
            lambda: self.api.create_task(3, "Example"),
        )

        for operation in operations:
            for result in (None, False, True, 0, -1, "8"):
                with self.subTest(result=result):
                    self.rpc.return_value = result

                    with self.assertRaises(LeantimeError):
                        operation()

    def test_create_task_with_default_values(self):
        self.rpc.return_value = 12

        self.assertEqual(
            self.api.create_task(3, "Example task"),
            12,
        )

        self.rpc.assert_called_once_with(
            "tickets.addTicket",
            {
                "values": {
                    "headline": "Example task",
                    "description": "",
                    "projectId": 3,
                    "type": "task",
                },
            },
        )

    def test_create_task_with_priority_and_description(self):
        self.rpc.return_value = 12

        self.api.create_task(
            3,
            "Example task",
            description="Example description",
            priority=2,
        )

        self.rpc.assert_called_once_with(
            "tickets.addTicket",
            {
                "values": {
                    "headline": "Example task",
                    "description": "Example description",
                    "projectId": 3,
                    "type": "task",
                    "priority": 2,
                },
            },
        )

    def test_create_completed_task_with_custom_done_status(self):
        self.rpc.side_effect = [
            {
                "-1": {
                    "statusType": "DONE",
                    "kanbanCol": False,
                },
                "7": {
                    "statusType": "DONE",
                    "kanbanCol": True,
                },
            },
            12,
        ]

        self.assertEqual(
            self.api.create_task(
                3,
                "Completed task",
                completed=True,
            ),
            12,
        )

        self.assertEqual(
            self.rpc.call_args_list,
            [
                call(
                    "tickets.getStatusLabels",
                    {"projectId": 3},
                ),
                call(
                    "tickets.addTicket",
                    {
                        "values": {
                            "headline": "Completed task",
                            "description": "",
                            "projectId": 3,
                            "type": "task",
                            "status": 7,
                        },
                    },
                ),
            ],
        )

    def test_missing_done_status_prevents_creation(self):
        self.rpc.return_value = {
            "3": {
                "statusType": "NEW",
                "kanbanCol": True,
            },
        }

        with self.assertRaisesRegex(
            LeantimeError, "No suitable Done status found"
        ):
            self.api.create_task(
                3,
                "Completed task",
                completed=True,
            )

        self.rpc.assert_called_once_with(
            "tickets.getStatusLabels",
            {"projectId": 3},
        )

    def test_move_task(self):
        self.rpc.return_value = True

        self.assertIs(
            self.api.move_task("12", "4"),
            True,
        )

        self.rpc.assert_called_once_with(
            "tickets.moveTicket",
            {"id": 12, "projectId": 4},
        )

    def test_update_task(self):
        self.rpc.return_value = True

        self.assertIs(
            self.api.update_task(
                12,
                headline="Updated task",
                priority=2,
            ),
            True,
        )

        self.rpc.assert_called_once_with(
            "tickets.updateTicket",
            {
                "values": {
                    "id": 12,
                    "headline": "Updated task",
                    "priority": 2,
                },
            },
        )

    def test_reject_unsuccessful_update_and_move(self):
        operations = (
            lambda: self.api.update_task(12, priority=2),
            lambda: self.api.move_task(12, 4),
        )

        for operation in operations:
            for result in (None, False, 0, 1, "true"):
                with self.subTest(result=result):
                    self.rpc.return_value = result

                    with self.assertRaises(LeantimeError):
                        operation()


if __name__ == "__main__":
    unittest.main()
