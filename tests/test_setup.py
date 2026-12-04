# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for interactive Leantime CLI setup."""

import unittest
from unittest.mock import patch
from getpass import GetPassWarning

from leantime_cli.setup import (
    validate_url,
    prompt_url,
    prompt_token,
    prompt_credentials,
)


class SetupTests(unittest.TestCase):

    def test_valid_https_url(self):
        self.assertEqual(
            validate_url(" https://example.invalid/ "),
            "https://example.invalid",
        )

    def test_valid_local_url(self):
        self.assertEqual(
            validate_url("http://localhost:8080"),
            "http://localhost:8080",
        )

    def test_invalid_urls(self):
        for url in (
            "",
            "example.invalid",
            "ftp://example.invalid",
            "https://",
            "https://example.invalid:abc",
            "https://example.invalid:99999",
            "https://example.invalid:0",
            "https://user:password@example.invalid",
            "https://example.invalid/?token=secret",
            "https://example.invalid/#fragment",
            "https://example.invalid/api/jsonrpc",
            "https://example .invalid",
        ):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    validate_url(url)

    @patch("builtins.print")
    @patch("builtins.input", side_effect=[
        "invalid",
        "https://example.invalid",
    ])
    def test_retry_invalid_url(self, user_input, output):
        self.assertEqual(
            prompt_url(),
            "https://example.invalid",
        )

    @patch("builtins.print")
    @patch("builtins.input", side_effect=[
        "http://localhost:8080",
        "y",
    ])
    def test_confirm_http(self, user_input, output):
        self.assertEqual(
            prompt_url(),
            "http://localhost:8080",
        )

    @patch("builtins.print")
    @patch("builtins.input", side_effect=[
        "http://localhost:8080",
        "",
        "https://example.invalid",
    ])
    def test_decline_http(self, user_input, output):
        self.assertEqual(
            prompt_url(),
            "https://example.invalid",
        )

    @patch("builtins.print")
    @patch("leantime_cli.setup.getpass", side_effect=[
        "",
        "test-token",
    ])
    def test_retry_empty_token(self, hidden_input, output):
        self.assertEqual(prompt_token(), "test-token")
        self.assertEqual(hidden_input.call_count, 2)
        self.assertNotIn("test-token", str(output.call_args_list))

    @patch("builtins.print")
    @patch(
        "leantime_cli.setup.getpass",
        side_effect=GetPassWarning,
    )
    def test_refuses_insecure_token_input(self, hidden_input, output):
        with self.assertRaises(RuntimeError):
            prompt_token()

    @patch("leantime_cli.setup.prompt_url")
    @patch("leantime_cli.setup.prompt_token")
    def test_collect_credentials(self, token, url):
        url.return_value = "https://example.invalid"
        token.return_value = "test-token"

        self.assertEqual(
            prompt_credentials(),
            {
                "LEANTIME_URL": "https://example.invalid",
                "LEANTIME_PAT": "test-token",
            },
        )


if __name__ == "__main__":
    unittest.main()
