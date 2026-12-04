# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Tests for helpful command-line argument errors."""

import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from leantime_cli.cli import main


class CLIErrorTests(unittest.TestCase):

    def setUp(self):
        self.client = self.enterContext(
            patch("leantime_cli.cli.Leantime")
        )

    def error_output(self, *args):
        output = io.StringIO()

        with redirect_stderr(output):
            with patch("sys.argv", ["lean", *args]):
                with self.assertRaises(SystemExit) as result:
                    main()

        self.assertEqual(result.exception.code, 2)
        self.client.assert_not_called()

        return output.getvalue()

    def test_unquoted_task_title(self):
        output = self.error_output(
            "add", "review", "server", "backups"
        )

        self.assertIn("usage: lean add", output)
        self.assertIn(
            "unrecognized arguments: server backups",
            output,
        )
        self.assertIn("enclose it in quotes", output)
        self.assertIn(
            'lean add "Review server backups"', output
        )
        self.assertIn("Run lean add --help", output)

    def test_unknown_option(self):
        output = self.error_output(
            "add", "Review backups", "--priorty", "high"
        )

        self.assertIn("usage: lean add", output)
        self.assertIn("--priorty", output)
        self.assertNotIn("Tip:", output)
        self.assertIn("Run lean add --help", output)

    def test_unquoted_project_name(self):
        output = self.error_output(
            "project", "add", "Home", "server"
        )

        self.assertIn("usage: lean project add", output)
        self.assertIn("enclose it in quotes", output)
        self.assertIn(
            'lean project add "Home server"', output
        )
        self.assertIn("Run lean project add --help", output)

    def test_unquoted_project_status_query(self):
        output = self.error_output(
            "status", "Home", "server"
        )

        self.assertIn("usage: lean status", output)
        self.assertIn("enclose it in quotes", output)

    def test_unquoted_search_query(self):
        output = self.error_output(
            "search", "server", "backups"
        )

        self.assertIn("usage: lean search", output)
        self.assertIn("enclose it in quotes", output)

    def test_unquoted_edit_title(self):
        output = self.error_output(
            "edit", "17", "--title", "Review", "backups"
        )

        self.assertIn("usage: lean edit", output)
        self.assertIn("enclose it in quotes", output)

    def test_unexpected_argument_for_done(self):
        output = self.error_output(
            "done", "17", "unexpected"
        )

        self.assertIn("usage: lean done", output)
        self.assertNotIn("Tip:", output)
        self.assertIn("Run lean done --help", output)

    def test_existing_move_error_preserved(self):
        output = self.error_output(
            "move", "17", "9"
        )

        self.assertIn("usage: lean move", output)
        self.assertIn("invalid choice", output)
        self.assertIn("choose from 'to'", output)

    def test_missing_required_argument(self):
        output = self.error_output("add")

        self.assertIn("usage: lean add", output)
        self.assertIn("required", output)


if __name__ == "__main__":
    unittest.main()
