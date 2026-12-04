# Leantime API Reference

This document describes the Leantime JSON-RPC methods used by the CLI and YAML importer, together with the behaviour of the reusable Python API client.

## Overview

The API client is implemented in `leantime_cli/leantime_api.py`.

Both the CLI and YAML importer use this shared client rather than implementing their own HTTP requests.

The client is synchronous and uses a persistent `requests.Session` for HTTP communication.

## Configuration

The client reads configuration from `~/.config/leantime-cli/.env` by default.

If `XDG_CONFIG_HOME` is set to an absolute path, the configuration file is located at `$XDG_CONFIG_HOME/leantime-cli/.env` instead.

Configuration loading and validation are handled by the shared `leantime_cli/leantime_config.py` module.

| Variable | Purpose |
|---|---|
| LEANTIME_URL | Base URL of the Leantime instance |
| LEANTIME_PAT | Personal access token |

Example:

```dotenv
LEANTIME_URL=http://localhost:8080
LEANTIME_PAT=replace_with_your_personal_access_token
```

The CLI also supports the separate `LEANTIME_INBOX` configuration setting.

The current API client reads the configuration file directly. It does not load configuration from operating system environment variables.

The configuration parser supports simple key=value entries, blank lines and full-line comments.

Keep the personal access token private. Use HTTPS or an appropriately secured private connection when communicating with a remote Leantime instance.

## Authentication

Requests use personal access token authentication:

```http
Authorization: Bearer PERSONAL_ACCESS_TOKEN
Content-Type: application/json
```

Available operations depend on the authenticated user's permissions and project access.

## JSON-RPC endpoint

All API requests use HTTP POST:

```text
/api/jsonrpc
```

The client appends this endpoint to the configured base URL after removing any trailing slash.

Example request:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "leantime.rpc.projects.getAllProjects",
  "params": {}
}
```

The client automatically adds the `leantime.rpc.` prefix to method names.

Request identifiers are sequential integers beginning at 1 for each client instance.

## Verified API methods

| Method | Purpose |
|---|---|
| projects.getAllProjects | Retrieve accessible projects |
| projects.addProject | Create a project |
| tickets.getAll | Retrieve accessible tickets |
| tickets.getPriorityLabels | Retrieve priority mappings |
| tickets.getStatusLabels | Retrieve status mappings |
| tickets.addTicket | Create a ticket |
| tickets.updateTicket | Update an existing ticket |
| tickets.moveTicket | Move a ticket to another project |

These methods have been tested against the development Leantime installation.

Compatibility across other Leantime versions has not yet been established.

## Python client

Initialise the client:

```python
from leantime_cli.leantime_api import Leantime

api = Leantime()
```

### Generic RPC requests

```python
result = api.rpc("projects.getAllProjects")
```

Parameters can be supplied as a dictionary:

```python
result = api.rpc(
    "tickets.getAll",
    {"searchCriteria": {"currentProject": 123}},
)
```

The client returns the JSON-RPC result directly. Results may have different types depending on the method.

### Retrieve projects

```python
projects = api.projects()
```

Calls `projects.getAllProjects`.

The client expects a list and raises `LeantimeError` if a different result type is returned.

### Retrieve tasks

Retrieve accessible tickets:

```python
tasks = api.tasks()
```

Retrieve tickets for a particular project:

```python
tasks = api.tasks(project_id=123)
```

Calls `tickets.getAll` using the `searchCriteria` parameter.

When a project ID is provided, the client sets `currentProject` in the search criteria.

Results can include completed tickets and other ticket types, such as milestones.

Filtering ordinary tasks is handled by higher-level application code.

### Retrieve priority mappings

```python
priorities = api.priorities()
```

Calls `tickets.getPriorityLabels`.

Default mappings observed during development:

| ID | Priority |
|---|---|
| 1 | Critical |
| 2 | High |
| 3 | Medium |
| 4 | Low |
| 5 | Lowest |

The importer retrieves priority mappings dynamically.

These observed values should not be treated as a universal API contract.

### Retrieve status mappings

```python
statuses = api.statuses(project_id=123)
```

Calls `tickets.getStatusLabels`.

Status metadata can vary between projects.

Mappings observed during development:

| ID | Status | Status type |
|---|---|---|
| 3 | New | NEW |
| 1 | Blocked | INPROGRESS |
| 4 | In Progress | INPROGRESS |
| 2 | Waiting for Approval | INPROGRESS |
| 0 | Done | DONE |
| -1 | Archived | DONE |

Status metadata includes `statusType` and `kanbanCol`.

The client uses this metadata to identify a suitable completion status when creating completed tasks.

### Create a project

```python
project_id = api.create_project(
    name="Example project",
    description="Example project description",
)
```

Calls `projects.addProject` with the following values:

```json
{
  "values": {
    "name": "Example project",
    "details": "Example project description",
    "clientId": 0
  }
}
```

The client expects a positive integer project ID.

The current implementation uses a fixed client ID of 0. Configurable client assignment is not yet supported.

### Create a task

```python
task_id = api.create_task(
    project_id=123,
    title="Review documentation",
    description="Check the installation instructions.",
    priority=2,
    completed=False,
)
```

Calls `tickets.addTicket`.

| Field | Purpose |
|---|---|
| headline | Task title |
| description | Task description |
| projectId | Parent project |
| type | Set to task |
| priority | Optional numeric priority ID |
| status | Optional completion status ID |

If priority is not supplied, the priority field is omitted.

When completed is false, the status field is omitted and Leantime determines the initial status.

When completed is true, the client retrieves the project's status mappings and selects the first status with:

- `statusType` equal to `DONE`.
- A truthy `kanbanCol` value.

This selects the normal Done status on the development installation rather than Archived.

If no suitable status is found, the client raises `LeantimeError`.

Task creation must return a positive integer task ID.

### Update a task

```python
api.update_task(123, priority=2)
```

Multiple fields can be supplied:

```python
api.update_task(
    123,
    headline="Updated title",
    description="Updated description",
    priority=3,
)
```

Calls `tickets.updateTicket`:

```json
{
  "values": {
    "id": 123,
    "priority": 2
  }
}
```

The current implementation expects the result to be Boolean true.

The client passes update fields directly to Leantime.

Additional fields should be verified against the relevant Leantime implementation before being exposed through the CLI or importer.

### Move a task

```python
api.move_task(task_id=123, project_id=4)
```

Calls `tickets.moveTicket` with the following parameters:

```json
{
  "id": 123,
  "projectId": 4
}
```

Both identifiers are converted to integers before the API
request is made.

The client expects a Boolean true result. Other results
raise `LeantimeError`.

The CLI checks that the task's current status is compatible
with the destination project's status configuration before
calling this method.

These checks are performed by the CLI, not by the reusable
API client itself.

Task movement, including movement of completed tasks, has
been integration-tested against Leantime 3.17.0.

Compatibility with arbitrary custom project statuses has
not yet been comprehensively tested.

## Request pacing

The client enforces a minimum interval of one second between HTTP request start times within each instance.

Timing uses Python's monotonic clock.

This helps avoid excessive API traffic during large imports.

The interval is a conservative development setting, not a confirmed Leantime rate-limit policy.

Separate client instances and processes do not share rate-limiting state.

## HTTP 429 handling

When Leantime returns HTTP 429 Too Many Requests, the client retries the request.

Current behaviour:

- Maximum of five retries after the initial request.
- The original JSON-RPC request ID is retained.
- Retry-After headers are respected when parseable.
- Numeric Retry-After values are interpreted as seconds.
- HTTP-date Retry-After values are also supported.
- Header-derived delays have a minimum of one second.
- Fallback delays begin at 60 seconds and double, up to a maximum of 300 seconds.
- Retry-After delays are not subject to the fallback cap.
- Retry progress is printed to standard output.
- Each HTTP request uses a 30-second Requests timeout.

If all retries fail, the final HTTP error is raised.

Other HTTP errors and network failures are not automatically retried.

This avoids blindly repeating write operations when it is unclear whether Leantime processed the request.

## Error handling

The client defines a custom exception:

```python
class LeantimeError(Exception):
    pass
```

It raises this exception for:

- JSON-RPC error responses.
- Unexpected response identifiers.
- Responses without a result field.
- Unexpected project or task list result types.
- Unsuccessful project or task creation results.
- Unsuccessful task update results.
- Unsuccessful task movement results.
- Missing suitable completion statuses.

HTTP errors are raised through Requests.

Network failures, JSON decoding errors and configuration errors may propagate as their original exceptions.

HTTP success alone does not indicate JSON-RPC success.

The client checks for JSON-RPC errors before validating the response identifier and result field.

Full JSON-RPC response schema validation and consistent exception handling are not yet implemented.

## Design decisions

### Shared API client

Centralising API communication allows the CLI and importer to reuse authentication, request pacing, error handling and API method implementations.

### Conservative write retries

Automatically repeating an ambiguous failed write could create duplicate projects or tasks.

Only explicit HTTP 429 responses currently trigger automatic retries.

### Dynamic mappings

Priority and status metadata can differ between Leantime installations or projects.

Application code should retrieve mappings from the API rather than assume fixed identifiers.

### Explicit operations

The YAML importer creates missing projects and tasks but does not automatically overwrite existing records.

The CLI provides separate commands for intentional task updates.

## Current limitations

- Client assignment for new projects is fixed.
- Request pacing and retry settings are hardcoded.
- Request pacing is not shared between processes.
- The client is synchronous.
- Error handling is not fully normalised.
- Tested against Leantime 3.17.0; broader version compatibility is unverified.

These limitations are candidates for future development.
