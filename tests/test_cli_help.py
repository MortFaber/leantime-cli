# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for CLI help and command discoverability."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from leantime_cli.cli import main


class CLIHelpTests(unittest.TestCase):

    def setUp(self):
        self.client = self.enterContext(
            patch("leantime_cli.cli.Leantime")
        )

    def help_output(self, *args):
        output = io.StringIO()

        with redirect_stdout(output):
            with patch("sys.argv", ["lean", *args, "--help"]):
                with self.assertRaises(SystemExit) as result:
                    main()

        self.assertEqual(result.exception.code, 0)
        self.client.assert_not_called()

        return " ".join(output.getvalue().split())

    def test_main_help(self):
        output = self.help_output()

        for text in (
            "Commands:",
            "Getting started:",
            "Examples:",
            "lean setup",
            "lean triage",
            'lean add "My first task"',
            "Run lean COMMAND --help",
            "containing spaces in quotes",
        ):
            self.assertIn(text, output)

    def test_all_command_help_screens(self):
        commands = (
            "setup",
            "projects",
            "project",
            "status",
            "tasks",
            "task",
            "search",
            "add",
            "move",
            "done",
            "reopen",
            "edit",
            "inbox",
            "triage",
        )

        for command in commands:
            with self.subTest(command=command):
                output = self.help_output(command)

                self.assertIn(
                    f"usage: lean {command}", output
                )
                self.assertIn("Examples:", output)

    def test_add_help_explains_default_inbox(self):
        output = self.help_output("add")

        self.assertIn("defaults to your inbox", output)
        self.assertIn("use quotes for multiple words", output)
        self.assertIn("--priority", output)

    def test_nested_project_help(self):
        output = self.help_output("project", "add")

        self.assertIn("usage: lean project add", output)
        self.assertIn("Create a new project", output)
        self.assertIn(
            'lean project add "Home server"', output
        )


if __name__ == "__main__":
    unittest.main()
