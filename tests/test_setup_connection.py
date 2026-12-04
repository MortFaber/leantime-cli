# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for interactive setup connection verification."""

import unittest
from unittest.mock import patch

import requests

from leantime_cli.leantime_api import LeantimeError
from leantime_cli.setup import (
    ConnectionCheckError,
    verify_connection,
    connect_interactively,
)


class SetupConnectionTests(unittest.TestCase):

    def setUp(self):
        self.config = {
            "LEANTIME_URL": "https://example.invalid",
            "LEANTIME_PAT": "test-token",
        }

    @patch("leantime_cli.setup.Leantime")
    def test_successful_connection(self, client):
        api = client.return_value
        projects = [{"id": 1, "name": "Inbox"}]
        api.projects.return_value = projects

        self.assertEqual(
            verify_connection(self.config),
            (api, projects),
        )

        client.assert_called_once_with(config=self.config)
        api.session.close.assert_not_called()

    @patch("leantime_cli.setup.Leantime")
    def test_authentication_failure(self, client):
        response = requests.Response()
        response.status_code = 401

        api = client.return_value
        api.projects.side_effect = (
            requests.exceptions.HTTPError(response=response)
        )

        with self.assertRaisesRegex(
            ConnectionCheckError, "Access denied"
        ):
            verify_connection(self.config)

        api.session.close.assert_called_once()

    @patch("leantime_cli.setup.Leantime")
    def test_connection_failure(self, client):
        api = client.return_value
        api.projects.side_effect = (
            requests.exceptions.ConnectionError()
        )

        with self.assertRaisesRegex(
            ConnectionCheckError, "Could not reach"
        ):
            verify_connection(self.config)

        api.session.close.assert_called_once()

    @patch("leantime_cli.setup.Leantime")
    def test_connection_timeout(self, client):
        client.return_value.projects.side_effect = (
            requests.exceptions.Timeout()
        )

        with self.assertRaisesRegex(
            ConnectionCheckError, "timed out"
        ):
            verify_connection(self.config)

    @patch("leantime_cli.setup.Leantime")
    def test_sensitive_api_error_is_hidden(self, client):
        client.return_value.projects.side_effect = (
            LeantimeError("Unexpected response: test-token")
        )

        with self.assertRaises(ConnectionCheckError) as error:
            verify_connection(self.config)

        self.assertNotIn("test-token", str(error.exception))

    @patch("builtins.print")
    @patch("builtins.input", return_value="y")
    @patch("leantime_cli.setup.verify_connection")
    @patch("leantime_cli.setup.prompt_credentials")
    def test_retry_connection(
        self, credentials, verify, user_input, output
    ):
        credentials.return_value = self.config

        api = object()
        projects = [{"id": 1, "name": "Inbox"}]

        verify.side_effect = [
            ConnectionCheckError("Connection failed"),
            (api, projects),
        ]

        self.assertEqual(
            connect_interactively(),
            (self.config, api, projects),
        )

        self.assertEqual(credentials.call_count, 2)
        self.assertEqual(verify.call_count, 2)

    @patch("builtins.print")
    @patch("builtins.input", return_value="")
    @patch("leantime_cli.setup.verify_connection")
    @patch("leantime_cli.setup.prompt_credentials")
    def test_cancel_after_connection_failure(
        self, credentials, verify, user_input, output
    ):
        credentials.return_value = self.config
        verify.side_effect = ConnectionCheckError("Failed")

        self.assertIsNone(connect_interactively())
        verify.assert_called_once()


if __name__ == "__main__":
    unittest.main()
