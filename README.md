# Leantime CLI

Manage your Leantime projects and tasks directly from
your terminal.

Leantime CLI is a lightweight, independent command-line
application for Leantime. It makes it easy to capture
tasks, organise projects, track progress and import
entire project plans without opening the web interface.

## What can it do?

- Connect to Leantime using a guided setup wizard.
- Quickly capture tasks without interrupting your work.
- View your projects and their completion progress.
- Find outstanding tasks and filter them by priority.
- Search your tasks and descriptions.
- Create new projects directly from the terminal.
- Move tasks between projects.
- Complete, reopen and edit existing tasks.
- Interactively organise your inbox.
- Create destination projects while organising tasks.
- Edit individual tasks using interactive menus.
- Discover commands through built-in help and usage examples.
- Import entire projects and task lists from YAML files.

## A quick look

List your projects:

```bash
lean projects
```

```text
████████████░░░░░░░░  60% (6/10) #1 Website maintenance
█████░░░░░░░░░░░░░░░  25% (2/8)  #2 Infrastructure
░░░░░░░░░░░░░░░░░░░░   0% (0/3)  #3 Inbox
```

Quickly capture something you need to do:

```bash
lean add "Review server backups"
```

Create a task directly in a project:

```bash
lean add "Test backup recovery" -p Infrastructure --priority high
```

See what still needs doing:

```bash
lean status Infrastructure
```

## An everyday workflow

Capture ideas and tasks as they occur:

```bash
lean add "Investigate backup options"
lean add "Update server documentation"
lean add "Review firewall rules" --priority high
```

These tasks are added to your configured inbox unless
you specify another project.

When you are ready to organise them, run:

```bash
lean triage
```

You can work through your outstanding inbox tasks one
at a time:

- Move tasks to existing projects.
- Create new projects and move tasks into them.
- Change priorities.
- Edit titles and descriptions.
- Complete tasks, with the option to move them afterwards.
- Skip tasks you are not ready to organise.

Changes are saved as you go. You can exit and return
later without losing your confirmed changes.

To edit any individual task interactively, run:

```bash
lean edit 123
```

Replace 123 with the task ID shown in your task listings.

You can also make changes directly without opening a menu:

```bash
lean edit 123 --priority high
lean done 123
```

## Getting started

You will need:

- Linux with Python 3.12 or newer.
- Access to a working Leantime installation.
- A Leantime user account and personal access token.

We recommend installing Leantime CLI using pipx,
which keeps Python applications and their dependencies
separate from your operating system.

On Ubuntu, install pipx and Git if you do not already
have them:

```bash
sudo apt install pipx git
pipx ensurepath
```

Close and reopen your terminal before continuing.

Install Leantime CLI:

```bash
pipx install git+https://github.com/mortfaber/leantime-cli.git@v0.1.0
```

This installs version 0.1.0 directly from GitHub.

Once installation is complete, run:

```bash
lean setup
```

The setup wizard will guide you through connecting to
your Leantime account and choosing your default inbox.

No manual configuration file editing is necessary.
Manual configuration is also supported.

Our [step-by-step installation guide](docs/installation.md)
explains how to install the application, create your
personal access token and connect to your Leantime account.

Once configured, you can use the application from anywhere
in your terminal.

## Command overview

| Command | Description |
|---|---|
| `lean setup` | Configure your Leantime connection |
| `lean projects` | List projects and progress |
| `lean project add "New project"` | Create a project |
| `lean status infrastructure` | Show outstanding project tasks |
| `lean status infrastructure --all` | Include completed tasks |
| `lean tasks` | List outstanding tasks |
| `lean tasks --priority high` | Filter tasks by priority |
| `lean task 123` | View task details |
| `lean search backup` | Search tasks |
| `lean inbox` | View your inbox |
| `lean triage` | Interactively organise your inbox |
| `lean add "New task"` | Create an inbox task |
| `lean move 123 to Inbox` | Move a task to another project |
| `lean done 123` | Complete a task |
| `lean reopen 123` | Reopen a task |
| `lean edit 123` | Open the interactive task editor |
| `lean edit 123 --priority high` | Change a task's priority |

Run `lean --help` to see the available commands,
getting-started instructions and practical examples.

Every command also has its own help screen:

```bash
lean add --help
lean edit --help
lean project add --help
```

Put titles, names and descriptions containing spaces
inside quotation marks, for example:

```bash
lean add "Review server backups"
```

Common argument mistakes are accompanied by helpful
usage instructions and relevant hints.

See the [CLI reference](docs/cli-reference.md) for
additional options and examples.

## Import projects and tasks

The included YAML importer lets you create entire projects
and task lists from structured files.

You can use it for project templates, existing task lists,
planning documents or project plans generated by other tools.

The repository includes an [example YAML project](examples/example-project.yaml)
to help you get started.

If you installed Leantime CLI directly using pipx,
download the example file by opening the link above and
using GitHub's download option.

Open a terminal in the directory containing the downloaded
file and preview the import:

```bash
lean-import example-project.yaml
```

When you are happy with the preview, apply the import:

```bash
lean-import example-project.yaml --apply
```

If you have cloned the source repository, the example
is available at `examples/example-project.yaml` instead.

Preview mode is the default, so you can review what will
be created before making any changes.

Existing projects and tasks are matched by name.
Existing tasks are skipped rather than overwritten.

See the [YAML format guide](docs/yaml-format.md) for
supported fields, examples and import instructions.

## Documentation

- [Installation guide](docs/installation.md)
- [CLI reference](docs/cli-reference.md)
- [YAML format guide](docs/yaml-format.md)
- [Technical API reference](docs/api-reference.md)
- [Changelog](CHANGELOG.md)

## Development status

Leantime CLI is an early-stage application with working
task management, interactive workflows and YAML importing.

The application has been tested in the following environment:

| Component | Tested version |
|---|---|
| Operating system | Ubuntu 24.04 LTS |
| Python | 3.12.3 |
| Leantime | 3.17.0 |

Both pipx and Python virtual environment installations
have been tested.

Other Linux distributions, Python versions and Leantime
versions may work but have not yet been extensively tested.
Windows and macOS compatibility has not been verified.

The application includes an automated test suite covering
configuration, API communication, importing, interactive
menus and command-line behaviour.

Feedback, suggestions and bug reports are welcome.

### Current limitations

- Some terminal status and priority labels use default mappings.
- Moving tasks requires compatible statuses in both projects.
- Confirmed changes are saved immediately; there is no undo history.
- Interactive text entry currently supports single-line input.
- YAML imports do not overwrite existing tasks.
- Multi-step operations may leave successful changes in place
  if a later operation fails.

### Running automated tests

From the source repository, create a development environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
```

Run the test suite:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

The automated tests use simulated API responses and do not
require access to a live Leantime server.

## Roadmap

Planned improvements include:

- Continued expansion of automated test coverage.
- Due dates and upcoming task filters.
- Dynamic priority and status display.
- Terminal colours and shell autocompletion.
- Machine-readable JSON output.
- Expanded project management.
- Extended YAML import functionality.
- Compatibility testing across Leantime versions.

The roadmap describes areas for future development rather
than guaranteed features or release dates.

Feedback and suggestions are welcome.

## Project affiliation

This is an independent community project and is not an
official Leantime product.

## Licence

Leantime CLI is free and open-source software licensed under
the GNU General Public License version 3 (GPL-3.0-only).

You are free to use, modify and redistribute the application
under the terms of this licence.

Copyright (c) 2026 MortFaber.

See the [LICENSE](LICENSE) file for the full licence terms.
