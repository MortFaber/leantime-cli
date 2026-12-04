# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for API request pacing and rate-limit recovery."""

import json
import unittest
from email.utils import formatdate
from unittest.mock import call, patch

import requests

from leantime_cli.leantime_api import Leantime


class RateLimitTests(unittest.TestCase):

    def setUp(self):
        self.api = Leantime(config={
            "LEANTIME_URL": "https://example.invalid",
            "LEANTIME_PAT": "test-token",
        })

        self.addCleanup(self.api.session.close)

        # Simulated clocks. No real waiting is necessary.
        self.now = 1000.0
        self.wall_time = 1700000000.0

        self.start_patch(
            "leantime_cli.leantime_api.time.monotonic",
            side_effect=lambda: self.now,
        )

        self.start_patch(
            "leantime_cli.leantime_api.time.time",
            side_effect=lambda: self.wall_time,
        )

        self.sleep = self.start_patch(
            "leantime_cli.leantime_api.time.sleep",
            side_effect=self.advance_time,
        )

        self.post = self.start_patch(
            "leantime_cli.leantime_api.requests.Session.post"
        )

        self.output = self.start_patch("builtins.print")

    def start_patch(self, target, **kwargs):
        patcher = patch(target, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def advance_time(self, seconds):
        self.now += seconds
        self.wall_time += seconds

    def response(self, status=200, retry_after=None, request_id=1):
        response = requests.Response()
        response.status_code = status
        response.url = self.api.url
        response.encoding = "utf-8"

        response._content = json.dumps({
            "jsonrpc": "2.0",
            "id": request_id,
            "result": [],
        }).encode("utf-8")

        if retry_after is not None:
            response.headers["Retry-After"] = retry_after

        return response

    def test_first_request_has_no_delay(self):
        self.post.return_value = self.response()

        self.api.rpc("projects.getAllProjects")

        self.sleep.assert_not_called()

    def test_consecutive_requests_are_paced(self):
        self.post.side_effect = [
            self.response(request_id=1),
            self.response(request_id=2),
        ]

        self.api.rpc("projects.getAllProjects")
        self.api.rpc("tickets.getAll")

        self.sleep.assert_called_once_with(1.0)

    def test_wait_only_for_remaining_interval(self):
        self.post.side_effect = [
            self.response(request_id=1),
            self.response(request_id=2),
        ]

        self.api.rpc("projects.getAllProjects")

        self.advance_time(0.4)

        self.api.rpc("tickets.getAll")

        self.sleep.assert_called_once()

        self.assertAlmostEqual(
            self.sleep.call_args.args[0],
            0.6,
        )

    def test_no_delay_when_interval_has_elapsed(self):
        self.post.side_effect = [
            self.response(request_id=1),
            self.response(request_id=2),
        ]

        self.api.rpc("projects.getAllProjects")

        self.advance_time(2.0)

        self.api.rpc("tickets.getAll")

        self.sleep.assert_not_called()

    def test_numeric_retry_after(self):
        self.post.side_effect = [
            self.response(status=429, retry_after="15"),
            self.response(),
        ]

        result = self.api.rpc("projects.getAllProjects")

        self.assertEqual(result, [])
        self.sleep.assert_called_once_with(15.0)

        self.assertEqual(self.post.call_count, 2)

        # Retrying must preserve the original request.
        self.assertEqual(
            self.post.call_args_list[0],
            self.post.call_args_list[1],
        )

    def test_minimum_retry_delay(self):
        self.post.side_effect = [
            self.response(status=429, retry_after="0"),
            self.response(),
        ]

        self.api.rpc("projects.getAllProjects")

        self.sleep.assert_called_once_with(1)

    def test_http_date_retry_after(self):
        retry_after = formatdate(
            self.wall_time + 25,
            usegmt=True,
        )

        self.post.side_effect = [
            self.response(
                status=429,
                retry_after=retry_after,
            ),
            self.response(),
        ]

        self.api.rpc("projects.getAllProjects")

        self.sleep.assert_called_once_with(25.0)

    def test_past_http_date_retry_after(self):
        retry_after = formatdate(
            self.wall_time - 30,
            usegmt=True,
        )

        self.post.side_effect = [
            self.response(
                status=429,
                retry_after=retry_after,
            ),
            self.response(),
        ]

        self.api.rpc("projects.getAllProjects")

        self.sleep.assert_called_once_with(1)

    def test_invalid_retry_after_uses_fallback(self):
        self.post.side_effect = [
            self.response(
                status=429,
                retry_after="not a valid delay",
            ),
            self.response(),
        ]

        self.api.rpc("projects.getAllProjects")

        self.sleep.assert_called_once_with(60)

    def test_retry_limit_and_capped_backoff(self):
        self.post.side_effect = [
            self.response(status=429)
            for _ in range(6)
        ]

        with self.assertRaises(requests.HTTPError):
            self.api.rpc("projects.getAllProjects")

        # One original request plus five retries.
        self.assertEqual(self.post.call_count, 6)

        self.assertEqual(
            self.sleep.call_args_list,
            [
                call(60),
                call(120),
                call(240),
                call(300),
                call(300),
            ],
        )

        # Every retry must use the same request ID.
        identifiers = [
            request.kwargs["json"]["id"]
            for request in self.post.call_args_list
        ]

        self.assertEqual(identifiers, [1] * 6)


if __name__ == "__main__":
    unittest.main()
