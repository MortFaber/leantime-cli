# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for the interactive triage CLI entry point."""

import io
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from leantime_cli.cli import main
from leantime_cli.leantime_api import LeantimeError


class CLITriageTests(unittest.TestCase):

    def setUp(self):
        self.client = self.enterContext(
            patch("leantime_cli.cli.Leantime")
        )

        self.api = self.client.return_value

        self.inbox = self.enterContext(
            patch(
                "leantime_cli.cli.inbox_name",
                return_value="3",
            )
        )

        self.triage = self.enterContext(
            patch(
                "leantime_cli.triage.run_triage",
                return_value=0,
            )
        )

        self.stdout = io.StringIO()
        self.stderr = io.StringIO()

        self.enterContext(redirect_stdout(self.stdout))
        self.enterContext(redirect_stderr(self.stderr))

    def run_cli(self, *args):
        with patch("sys.argv", ["lean", *args]):
            return main()

    def test_triage_help(self):
        for args in (
            ("--help",),
            ("triage", "--help"),
        ):
            with self.subTest(args=args):
                with self.assertRaises(SystemExit) as result:
                    self.run_cli(*args)

                self.assertEqual(result.exception.code, 0)

        self.assertIn("triage", self.stdout.getvalue())
        self.client.assert_not_called()

    def test_dispatch_and_exit_codes(self):
        for code in (0, 1, 130):
            with self.subTest(code=code):
                self.triage.return_value = code

                self.assertEqual(
                    self.run_cli("triage"), code
                )

        self.assertEqual(self.triage.call_count, 3)
        self.triage.assert_called_with(self.api, "3")

        self.assertEqual(
            self.api.session.close.call_count, 3
        )

        self.api.projects.assert_not_called()
        self.api.tasks.assert_not_called()

    def test_api_failure_closes_connection(self):
        self.triage.side_effect = LeantimeError(
            "Simulated inbox loading failure"
        )

        self.assertEqual(self.run_cli("triage"), 1)

        self.api.session.close.assert_called_once()

        self.assertIn(
            "Simulated inbox loading failure",
            self.stderr.getvalue(),
        )

    def test_keyboard_interrupt_closes_connection(self):
        self.triage.side_effect = KeyboardInterrupt()

        self.assertEqual(self.run_cli("triage"), 130)

        self.api.session.close.assert_called_once()

        self.assertIn(
            "Triage interrupted.",
            self.stdout.getvalue(),
        )

    def test_configuration_failure_closes_connection(self):
        self.inbox.side_effect = ValueError(
            "Simulated configuration failure"
        )

        self.assertEqual(self.run_cli("triage"), 1)

        self.triage.assert_not_called()
        self.api.session.close.assert_called_once()

    def test_reject_unexpected_arguments(self):
        with self.assertRaises(SystemExit) as result:
            self.run_cli("triage", "unexpected")

        self.assertEqual(result.exception.code, 2)
        self.client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
