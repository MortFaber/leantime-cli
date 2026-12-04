# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for API client configuration."""

import unittest
from unittest.mock import patch

from leantime_cli.leantime_api import Leantime


class APIConfigTests(unittest.TestCase):

    def setUp(self):
        self.config = {
            "LEANTIME_URL": "https://example.invalid/",
            "LEANTIME_PAT": "test-token",
        }

    @patch("leantime_cli.leantime_api.load_config")
    def test_loads_saved_configuration(self, load_config):
        load_config.return_value = self.config

        api = Leantime()
        self.addCleanup(api.session.close)

        load_config.assert_called_once_with()

        self.assertEqual(
            api.url,
            "https://example.invalid/api/jsonrpc",
        )

        self.assertEqual(
            api.session.headers["Authorization"],
            "Bearer test-token",
        )

    @patch("leantime_cli.leantime_api.load_config")
    def test_accepts_explicit_configuration(self, load_config):
        api = Leantime(config=self.config)
        self.addCleanup(api.session.close)

        load_config.assert_not_called()

        self.assertEqual(
            api.url,
            "https://example.invalid/api/jsonrpc",
        )

        self.assertEqual(
            api.session.headers["Authorization"],
            "Bearer test-token",
        )


if __name__ == "__main__":
    unittest.main()
