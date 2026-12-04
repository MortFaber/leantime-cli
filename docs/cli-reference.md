# CLI Reference

The Leantime CLI provides terminal-based access to projects and tasks without requiring the Leantime web interface.

## Running the CLI

Once installed, you can run Leantime CLI from anywhere
in your terminal:

```bash
lean COMMAND [OPTIONS]
```

If you have not installed the application yet, follow the
[installation guide](installation.md).

## Command overview

| Command | Description |
|---|---|
| setup | Connect to Leantime and configure your inbox |
| projects | List projects and completion progress |
| project add | Create a new project |
| status | Display project tasks and progress |
| tasks | List and filter tasks |
| task | Display individual task details |
| search | Search task titles and descriptions |
| inbox | Display outstanding inbox tasks |
| triage | Interactively organise outstanding inbox tasks |
| add | Create a task |
| move | Move a task to another project |
| done | Complete a task |
| reopen | Reopen a task |
| edit | Interactively edit a task or update specific fields |

## Help

Display available commands:

```bash
lean --help
```

Display arguments for a specific command:

```bash
lean add --help
lean edit --help
```

The main help screen includes getting-started instructions
and practical examples.

Help screens work without a configured Leantime connection.

Put names, titles, descriptions and search queries containing
spaces inside quotation marks:

```bash
lean add "Review server backups"
lean search "server maintenance"
```

Without quotation marks, the shell treats each word as a
separate argument.

For common argument mistakes, Leantime CLI provides
command-specific usage instructions and relevant hints.
Invalid commands are not automatically corrected or executed.

## Projects

List accessible projects with completion progress bars.

```bash
lean projects
```

Example output:

```text
██████████░░░░░░░░░░  50% (5/10) Website maintenance
███████████████░░░░░  75% (3/4) Documentation
░░░░░░░░░░░░░░░░░░░░   0% (0/6) Infrastructure
```

Projects are sorted alphabetically. Each project is displayed with its numeric ID.

Completion percentages are calculated from ordinary tasks. Milestones and other ticket types are excluded.

Projects without tasks display 0% completion.

These percentages may differ from those displayed by Leantime itself.

## Interactive setup

Configure your Leantime connection by running:

```bash
lean setup
```

The setup wizard will guide you through:

- Entering your Leantime address.
- Securely entering your personal access token.
- Verifying your connection.
- Selecting or creating a default inbox project.
- Reviewing and saving your configuration.

Setup does not require an existing configuration file.

You can also run setup again to change your settings.
Existing configuration is protected until you confirm
the replacement.

Use the displayed navigation options to go back or cancel.
You can also press Ctrl+C to interrupt setup.

If you request a new inbox project, it is created only
after final confirmation. Project creation and local
configuration saving are separate operations.

See the [installation guide](installation.md) for more
information, including manual configuration.

## Create a project

Create a new project directly from your terminal:

```bash
lean project add "Website maintenance"
```

You can also include a description:

```bash
lean project add "Website maintenance" -d "Maintain and improve the website."
```

| Argument | Description |
|---|---|
| name | Required project name |
| -d, --description | Optional project description |

The command displays the ID of the newly created project.

If a project with the same name already exists, the command
reports an error instead of creating another project.

You can immediately start adding tasks to your new project:

```bash
lean add "Review website configuration" -p "Website maintenance"
```

## Project status

Display progress and tasks for projects matching a name.

```bash
lean status "Website maintenance"
```

Partial project names are supported:

```bash
lean status website
```

Matching is case-insensitive.

All matching projects are displayed.

### Options

| Argument | Description |
|---|---|
| query | Full or partial project name |
| --all | Include completed tasks |

By default, only outstanding tasks are displayed.

Include completed tasks:

```bash
lean status website --all
```

Example output:

```text
Website maintenance
===================
2/4 completed (50%) | 2 outstanding

  ○ #101   [High    ] Review security configuration (New)
  ○ #102   [Medium  ] Update documentation (In Progress)
  ✓ #103   [Low     ] Review page layout (Done)
  ✓ #104   [Unset   ] Create initial project (Done)
```

## Task listings

List outstanding tasks across accessible projects:

```bash
lean tasks
```

### Options

| Option | Description |
|---|---|
| --all | Include completed tasks |
| --priority PRIORITY | Filter by displayed priority label |

Examples:

```bash
lean tasks --priority high
lean tasks --priority critical
lean tasks --priority unset
lean tasks --all
lean tasks --priority medium --all
```

Priority filtering is case-insensitive.

Supported default display labels:

- Critical
- High
- Medium
- Low
- Lowest
- Unset

Tasks are sorted with outstanding tasks first, followed by priority rank and alphabetical title.

## Task details

Display information about an individual task using its numeric ID.

```bash
lean task 123
```

Displayed information includes:

- Task ID and title.
- Project.
- Status.
- Priority.
- Due date.
- Description.

Unset due dates are displayed as `Not set`.

Basic HTML tags are removed from the displayed description.

Completed tasks can also be viewed using this command.

## Search

Search accessible task titles and descriptions.

```bash
lean search backup
lean search "security review"
```

Searches are case-insensitive substring matches.

Both outstanding and completed tasks are included.

Description searches operate on the original description returned by Leantime, which may contain HTML markup.

## Inbox

Display outstanding tasks in the configured inbox project.

```bash
lean inbox
```

The inbox project is configured in `~/.config/leantime-cli/.env` (or the corresponding XDG configuration directory):

```dotenv
LEANTIME_INBOX=Inbox
```

If this setting is absent, the CLI defaults to `Inbox`.

The inbox project must already exist in Leantime and must be accessible to the authenticated user.

The inbox can be selected or created through the interactive
setup wizard:

```bash
lean setup
```

The configuration accepts a project name or numeric project ID.
The ordinary inbox and triage commands do not automatically
create a missing inbox.

## Interactive inbox triage

Use triage to work through outstanding tasks in your inbox,
one task at a time:

```bash
lean triage
```

Tasks are initially sorted by priority and title.
Completed and archived tasks are excluded.

The current task is displayed with its title, description,
priority and status.

```text
  1. Move to an existing project
  2. Move to a new project
  3. Change priority
  4. Edit task
  5. Complete task
  6. Skip for now

  q. Exit triage
```

### Organising tasks

Moving a task opens a project selection or creation menu.
After a successful move, triage advances to the next task.

When creating a project, entering an existing project name
offers to move the task to that project instead.

Task movement requires compatible statuses in the source
and destination projects.

Changing a priority saves the selected priority immediately
and returns to the current task.

Editing a task allows you to change its title, replace its
description or remove its description. Changes require
confirmation.

Replacing or removing an existing description displays
a warning because the previous text cannot be recovered
through Leantime CLI.

### Completing and skipping tasks

Completing a task requires confirmation.

After completion, you can:

- Move the completed task to an existing project.
- Create a new project and move the completed task into it.
- Leave the completed task in the inbox and continue.

Pressing Enter at this prompt leaves the completed task
in the inbox and advances to the next task.

Skipping leaves the task unchanged and advances the queue.
Skipped tasks remain available during future triage sessions.

### Ending a session

Enter q to exit triage. Where offered, enter b to return
to the previous menu.

Successful changes are saved immediately. Exiting a session
does not undo earlier changes.

The session summary reports reviewed, moved, completed,
edited and skipped tasks, along with priority changes.

A task that is completed and then moved contributes to
both the completion and movement totals.

The remaining inbox task count is retrieved from Leantime
at the end of the session when possible.

### Interruptions and errors

If an operation fails, triage stops rather than continuing
with potentially outdated task information.

Earlier successful changes remain saved.

Creating a project and moving a task are separate operations.
If movement fails, the newly created project may remain.

If an API request is interrupted, check Leantime before
retrying because the server may have accepted the change.

Triage uses a snapshot of outstanding tasks taken when the
session starts. Newly captured tasks will appear in the
next session.

## Create a task

Create a task in the default inbox:

```bash
lean add "Review documentation"
```

Create a task in another project:

```bash
lean add "Review server configuration" -p infrastructure
```

### Arguments and options

| Argument | Description |
|---|---|
| title | Required task title |
| -p, --project | Full or partial project name, or project ID |
| --priority | Task priority |
| -d, --description | Task description |

Example with all options:

```bash
lean add "Test backup recovery" \
    --project "Infrastructure" \
    --priority high \
    --description "Verify that encrypted backups can be restored."
```

If no project is specified, the configured inbox is used.

If no priority is specified, the priority field is omitted from the API request.

Priority names are resolved against the labels returned by Leantime. The special value `unset` is also supported by the CLI.

New tasks use the initial status determined by Leantime.

Task titles cannot be empty or consist only of whitespace.

The command displays the newly created task ID and project.

Unlike the YAML importer, this command does not check for existing tasks with the same title.

## Move a task

Move an existing task to another project using its task ID:

```bash
lean move 123 to Inbox
```

You can use a project name:

```bash
lean move 123 to "Website maintenance"
```

Or a project ID:

```bash
lean move 123 to 4
```

Use `lean projects` to find project IDs.

| Argument | Description |
|---|---|
| id | Numeric ID of the task |
| to | Required keyword |
| destination | Destination project name or ID |

The task retains its ID, priority and completion status.

If the task's current status is incompatible with the
destination project's status configuration, the move is
rejected rather than automatically changing its status.

If the task is already in the destination project, no
changes are made.

## Complete a task

Mark a task as completed:

```bash
lean done 123
```

The CLI retrieves the available statuses for the task's project and selects a suitable completion status.

If the task already has the target status, no update is performed.

## Reopen a task

Return a task to a suitable New status:

```bash
lean reopen 123
```

The target status is resolved dynamically from the project's status metadata.

This command can also move an in-progress or blocked task back to New.

If the task already has the target status, no update is performed.

## Edit a task

Update an existing task using its numeric ID.

### Interactive editing

Provide only the task ID to open the interactive editor:

```bash
lean edit 123
```

Replace 123 with the ID of the task you want to edit.

The editor displays the task's project, priority, status,
due date and description.

```text
  1. Change title
  2. Change description
  3. Remove description
  4. Change priority
  5. Change status
  6. Move to an existing project
  7. Move to a new project

  q. Finish editing
```

Priority and status selections are saved immediately.

Title and description changes require confirmation.
Replacing or removing an existing description also
displays a warning.

Project movement requires confirmation and compatible
statuses in the source and destination projects.

Available priorities and selectable workflow statuses
are retrieved from Leantime.

Unlike triage, the editor remains on the same task after
a successful change, including completion or project
movement.

Task information is retrieved again after each successful
change so that the editor reflects the saved state.

Enter q to finish editing. Earlier changes remain saved.

### Direct editing

Supply one or more editing options to make changes
without opening an interactive menu:

```bash
lean edit 123 --priority high
```

### Arguments and options

| Argument | Description |
|---|---|
| id | Required numeric task ID |
| --title | Replacement task title |
| --priority | Replacement priority |
| -d, --description | Replacement description |

Change the title:

```bash
lean edit 123 --title "Updated task title"
```

Change the description:

```bash
lean edit 123 -d "Updated task description"
```

Remove the description:

```bash
lean edit 123 -d ""
```

Unset the priority:

```bash
lean edit 123 --priority unset
```

Update multiple fields simultaneously:

```bash
lean edit 123 \
    --title "Verify backup recovery" \
    --priority critical \
    -d "Perform a complete recovery test."
```

Providing no editing options opens the interactive editor.

Direct editing options apply changes without interactive
confirmation, making them suitable for scripts.

An explicitly empty description removes the existing
description immediately.

Only explicitly supplied fields are sent to Leantime.

Task titles cannot be empty.

## Project name matching

Commands that display project status support multiple case-insensitive partial matches.

Task creation, task movement and inbox operations require a unique project match.

These operations also accept numeric project IDs. Use `lean projects` to find them.

The `status` command currently searches project names, not IDs.

For these operations:

1. Exact case-insensitive name matches take precedence.
2. Partial matches are considered if no exact match exists.
3. Multiple matches produce an error.
4. Missing projects produce an error.

Use the full project name if a partial name is ambiguous.

## Completion and status handling

A task is considered completed when its status type is `DONE`, or its displayed status is Done or Archived.

Both completed and archived tasks contribute towards project completion.

Task listings use the following symbols:

| Symbol | Meaning |
|---|---|
| ○ | Outstanding task |
| ✓ | Completed task |

Write operations retrieve project-specific status metadata dynamically.

Status display prefers labels returned with tasks and falls back to built-in default status labels.

Priority display currently uses built-in default mappings.

## Read and write operations

The following commands do not intentionally modify Leantime data:

- projects
- status
- tasks
- task
- search
- inbox

The following commands modify Leantime data:

- project add
- add
- move
- done
- reopen
- edit
- triage

Non-interactive write commands apply changes immediately
without confirmation or preview.

Interactive editing and triage require confirmation for
selected operations. Priority changes and status changes
within the standalone editor are saved immediately.

The setup command saves local configuration and may
also create an inbox project after confirmation.

There is no undo history for saved changes.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Successful operation |
| 1 | Application error or unsuccessful lookup |
| 2 | Invalid command-line arguments |
| 130 | Interactive editing or triage interrupted with Ctrl+C |

Command-line argument errors and general application errors
are printed to standard error.

Interactive workflows may display errors directly within
the session output, together with recovery instructions.

Exiting an interactive session normally is considered
successful.

A search or task listing with no matching tasks is still considered successful.

## Current limitations

- Only ordinary tasks are supported.
- Task deletion is not implemented.
- Project editing and deletion are not yet supported.
- Due dates can be displayed but cannot yet be created or edited.
- Task assignment is not implemented.
- Priority display and filtering use default mappings.
- Custom status handling has not been comprehensively tested.
- Machine-readable JSON output is not yet available.
- Shell autocompletion is not yet available.
- Ordinary CLI write commands do not support preview mode.
- Interactive text entry currently supports single-line input.
- Confirmed changes cannot be undone through Leantime CLI.
- Triage does not automatically reconcile concurrent external edits.
- Project creation and subsequent task movement are not transactional.
- Task listings are filtered locally after retrieval from Leantime.

## Related documentation

- [Project README](../README.md)
- [API reference](api-reference.md)
