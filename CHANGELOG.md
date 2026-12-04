# Changelog

Notable changes to this project will be documented here.

## 0.1.0

Initial release of Leantime CLI, an independent command-line
application for managing Leantime projects and tasks.

### Project and task management

- List projects with numeric IDs and completion progress bars.
- Create projects directly from the terminal.
- Look up projects by name or numeric ID.
- View outstanding and completed project tasks.
- List tasks across projects and filter by priority.
- Search task titles and descriptions.
- View individual task details.
- Quickly capture tasks into a configurable inbox.
- Create tasks directly in another project.
- Complete, reopen and edit tasks.
- Move tasks between projects with destination status
  compatibility checks.

### Interactive workflows

- Interactive inbox organisation using `lean triage`.
- Move tasks into existing or newly created projects.
- Optionally move tasks after completing them.
- Change task priorities immediately.
- Edit task titles and descriptions.
- Explicit warnings before replacing or removing descriptions.
- Skip tasks and return to them later.
- Triage session summaries and remaining inbox counts.
- Graceful cancellation and interruption handling.
- Standalone interactive task editing using `lean edit ID`.
- Dynamic status selection in the interactive editor.
- Existing-project suggestions when creating destination projects.
- Shared task movement and interactive editing components.
- Direct, non-interactive task editing remains supported.

### YAML importing

- Dedicated `lean-import` executable.
- Import entire projects and task lists from YAML files.
- Preview imports before applying changes.
- Structural validation of YAML input.
- Duplicate prevention for existing projects and tasks.
- Support for importing completed tasks.
- Dynamic priority and completion status mapping.
- Example YAML project included in the repository.

### Configuration and installation

- Interactive first-time configuration using `lean setup`.
- Hidden personal access token entry.
- Connection verification and retry handling.
- Interactive inbox selection and creation.
- Configuration review, navigation and cancellation.
- Permission-restricted configuration saving.
- Protection against unintended configuration overwrites.
- Reconfiguration of existing installations.
- Standard user configuration directory with XDG support.
- Helpful setup guidance when configuration is missing or invalid.
- Manual configuration and example configuration file.
- Standard Python packaging with `lean` and `lean-import`
  executable entry points.
- Installation using pipx or Python virtual environments.

### API communication and reliability

- Reusable Leantime JSON-RPC API client.
- Personal access token authentication.
- Shared configuration loading and validation.
- API request pacing and HTTP 429 retry handling.
- Interrupted import recovery through duplicate prevention.

### Documentation and testing

- Beginner-friendly installation and getting-started guide.
- Practical command examples and everyday workflow documentation.
- Comprehensive CLI, API and YAML format references.
- Built-in command help with descriptions and examples.
- Command-specific argument errors and quotation hints.
- 254 automated tests covering configuration, API communication,
  rate limiting, importing, interactive workflows and CLI behaviour.
- Automated tests do not require a live Leantime server.
- Tested with Ubuntu 24.04 LTS, Python 3.12.3 and Leantime 3.17.0.

### Licensing

- Released under the GNU General Public License version 3
  (GPL-3.0-only).

### Known limitations

- Imports do not update existing tasks.
- Imports and multi-step operations are not transactional.
- Some terminal status and priority labels use default mappings.
- Triage uses a snapshot of outstanding inbox tasks.
- Interactive text entry is currently single-line.
- Confirmed changes are saved immediately without undo history.
- Moving tasks requires compatible source and destination statuses.
- Broader automated coverage of general CLI commands is planned.
- Compatibility with other Leantime versions and operating
  systems has not been extensively tested.
