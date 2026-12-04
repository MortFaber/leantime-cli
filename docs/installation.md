# Installation Guide

This guide will walk you through installing Leantime CLI,
connecting it to your Leantime account and creating your
first task from the terminal.

## Before you begin

You will need:

- A computer running Linux with Python 3.12 or newer.
- Access to a working Leantime installation.
- A Leantime user account.

Leantime CLI has been tested on Ubuntu 24.04 LTS with
Leantime 3.17.0.

Other platforms and versions may work but have not yet
been extensively tested.

## Step 1: Install pipx and Git

We recommend using pipx to install Leantime CLI.

Pipx is a tool that installs Python applications and
manages their dependencies for you. It keeps applications
separate from your operating system's Python installation.

Git allows pipx to download Leantime CLI directly
from its GitHub repository.

First, check your Python version:

```bash
python3 --version
```

You should see Python 3.12 or newer.

If you are using an older version, you will need to
install a supported Python version before continuing.
Do not replace your operating system's Python installation.

On Ubuntu, open a terminal and run:

```bash
sudo apt install pipx git
```

Once installation has finished, run:

```bash
pipx ensurepath
```

This allows you to run applications installed by pipx
from anywhere in your terminal.

Close and reopen your terminal before continuing.

If you already have pipx and Git installed and working,
you can skip their installation.

## Step 2: Install Leantime CLI

### Recommended: Install directly from GitHub

Open a terminal and run:

```bash
pipx install git+https://github.com/mortfaber/leantime-cli.git@v0.1.0
```

This downloads and installs version 0.1.0 of Leantime CLI.

Pipx will also install the Python dependencies required
by the application.

You do not need to download the repository separately.

### Alternative: Install from the source repository

If you prefer to keep a local copy of the source code,
download it using Git:

```bash
git clone --branch v0.1.0 https://github.com/mortfaber/leantime-cli.git
cd leantime-cli
pipx install .
```

This also gives you access to the included example files,
documentation and automated tests.

You only need to use one of these installation methods.

### Verify your installation

Once installation is complete, you will have two commands
available:

| Command | Purpose |
|---|---|
| `lean` | Manage your Leantime projects and tasks |
| `lean-import` | Import projects and tasks from YAML files |

Check that installation was successful by running:

```bash
lean --help
lean-import --help
```

You should see the help information for both commands.

You can now continue to the setup wizard.

## Step 3: Connect to Leantime

Run the interactive setup wizard:

```bash
lean setup
```

The wizard will guide you through connecting to your
Leantime account.

You will be asked to:

1. Enter the address you normally use to access Leantime.
2. Create and enter a personal access token.
3. Choose an existing project or create a new one to use
   as your inbox.
4. Review and confirm your settings.

The wizard explains how to create a personal access token
in Leantime. Your token will be hidden when you enter it.

Your inbox is where new tasks are added when you do not
specify a project.

You can review your choices before saving anything.
If you change your mind, you can cancel setup without
losing any previously saved configuration.

Once you see **Setup complete!**, you are ready to use
Leantime CLI.

You can run `lean setup` again at any time to change
your connection or inbox.

Your connection settings and personal access token are
stored in a local, permission-restricted plaintext
configuration file. They are not stored in an encrypted
credential vault.

Use HTTPS when connecting to Leantime over an untrusted
network to protect your personal access token in transit.

Never share your configuration file or access token.

If you prefer to configure the application yourself, see
[Manual configuration](#manual-configuration) below.

## Step 4: Test your connection

Run:

```bash
lean projects
```

You should see your Leantime projects, along with
their completion percentages.

For example:

```text
██████████░░░░░░░░░░  50% (5/10) #1 Website maintenance
░░░░░░░░░░░░░░░░░░░░   0% (0/3)  #2 Inbox
```

If you can see your projects, Leantime CLI has
successfully connected to your account.

You can also check your configured inbox:

```bash
lean inbox
```

If something goes wrong, see the troubleshooting
section below.

## Step 5: Create your first task

You're now ready to start using Leantime CLI.

Try creating a task:

```bash
lean add "Explore Leantime CLI"
```

This creates a real task in your configured inbox.

View your inbox:

```bash
lean inbox
```

Each task has a numeric ID. You can use that ID
to view, edit, move or complete the task.

For more commands and examples, see the
[CLI reference](cli-reference.md).

## Step 6: Try the interactive features

Leantime CLI includes interactive menus for organising
your inbox and editing individual tasks.

Start an inbox triage session:

```bash
lean triage
```

You can move tasks into projects, create projects,
change priorities, edit descriptions, complete tasks
or skip them.

Enter q to exit when you have finished.

Changes are saved as you go, so you do not need to
organise your entire inbox in one session.

You can also open an interactive editor for any task:

```bash
lean edit 123
```

Replace 123 with an actual task ID from your inbox
or another task listing.

The editor allows you to change the task's title,
description, priority, status and project.

## Step 7: Discover more commands

You do not need to memorise every command.

Display the built-in help:

```bash
lean --help
```

This includes a command overview, getting-started
instructions and examples.

Individual commands also have their own help:

```bash
lean add --help
lean edit --help
lean move --help
```

Remember to put text containing spaces inside
quotation marks:

```bash
lean add "Review server backups"
```

For a complete list of commands and examples, see the
[CLI reference](cli-reference.md).

## Importing projects and tasks

Leantime CLI also includes a YAML importer.

An [example YAML project](../examples/example-project.yaml)
is included in the repository.

If you installed directly from GitHub using pipx,
download the example file from the link above.

Open a terminal in the directory containing the downloaded
file and run:

```bash
lean-import example-project.yaml
```

If you have cloned the source repository, you can run
the following command from its root directory instead:

```bash
lean-import examples/example-project.yaml
```

These commands preview what would be imported without
making any changes to your Leantime account.

To learn how to create your own project files, see
the [YAML format guide](yaml-format.md).

## Updating Leantime CLI

New versions will be published on the project's
[GitHub releases page](https://github.com/mortfaber/leantime-cli/releases).

Review the release notes and [changelog](../CHANGELOG.md)
before installing an update.

If you installed directly from GitHub, use the installation
command for the desired release with the `--force` option.

For example, the following command reinstalls version 0.1.0:

```bash
pipx install --force git+https://github.com/mortfaber/leantime-cli.git@v0.1.0
```

For a newer release, replace `v0.1.0` with the version
tag you want to install.

If you installed from a local source repository, obtain
the desired release's source files and run the following
command from that directory:

```bash
pipx install --force .
```

Your existing configuration is stored separately
from the application and does not need to be recreated.

## Uninstalling Leantime CLI

To remove the application, run:

```bash
pipx uninstall leantime-cli
```

This removes the installed application but does not
delete your Leantime projects, tasks or local settings.

You can also revoke the application's personal access
token through your Leantime account settings if you
no longer need it.

## Troubleshooting

### The terminal says command not found

Run:

```bash
pipx list
```

Check that leantime-cli is listed.

If it is installed but the lean command is unavailable,
run:

```bash
pipx ensurepath
```

Then close and reopen your terminal.

### Configuration not found

Run the interactive setup wizard:

```bash
lean setup
```

This will guide you through configuring your connection
and choosing an inbox.

If you prefer to inspect or edit your settings manually,
see [Manual configuration](#manual-configuration) below.

Do not share your configuration file when requesting help.

### Authentication failed

Check that your personal access token was copied
correctly and has not been revoked or expired.

Make sure you are connecting to the Leantime instance
where the token was created.

To update your token or connection settings, run:

```bash
lean setup
```

### Unable to connect

Check that you can access your Leantime installation
in your web browser.

If you normally need a VPN or private network connection
to access Leantime, make sure that connection is active.

To verify or change your configured connection settings,
run:

```bash
lean setup
```

### Inbox project not found

Your configured inbox project may have been renamed,
deleted or become inaccessible to your Leantime account.

Run:

```bash
lean setup
```

The setup wizard allows you to choose an existing
project or create a new one to use as your inbox.

You can also list your accessible projects using:

```bash
lean projects
```

## Manual configuration

Interactive setup is the recommended approach, but you
can also configure Leantime CLI manually.

This is useful if you prefer editing configuration files,
are migrating from another machine or are preparing an
automated installation.

If you already have a configuration file, editing it will
change your existing settings.

### Create a personal access token

A personal access token allows Leantime CLI to
authenticate with your Leantime account without requiring
your account password.

Use HTTPS over untrusted networks to protect the token
while communicating with your Leantime installation.

To create a token:

1. Log in to the Leantime web interface.
2. Click your user icon in the top-right corner.
3. Select Settings.
4. Under Account Settings, select Personal Access Token.
5. Click Create Token.
6. Give your token a recognisable name, such as
   Leantime CLI. You can choose any name you like.
7. Click Create Token to generate your token.
8. Copy the token and keep it somewhere secure, such as
   your password manager.

You will need this token in the next step.

**Important:** The token itself is only displayed when
it is created. You will not be able to view it again
in Leantime.

If you lose it, you will need to create a new token.

Treat your personal access token like a password.
Do not share it with other people or include it in
screenshots, support requests or public files.

### Configure your Leantime connection

Leantime CLI needs to know where your Leantime
installation is located and which personal access
token to use.

First, create a directory to store your settings:

```bash
mkdir -p ~/.config/leantime-cli
chmod 700 ~/.config/leantime-cli
touch ~/.config/leantime-cli/.env
chmod 600 ~/.config/leantime-cli/.env
```

These commands create the configuration directory
and file, if they do not already exist, and restrict
access to your user account.

An existing configuration file will not be overwritten
by these commands.

Now open your configuration file:

```bash
nano ~/.config/leantime-cli/.env
```

Nano is a simple terminal-based text editor.

Enter the following three lines:

```dotenv
LEANTIME_URL=https://leantime.example.com
LEANTIME_PAT=your_personal_access_token
LEANTIME_INBOX=Inbox
```

Replace the example values with your own information:

#### LEANTIME_URL

The address you normally use to access Leantime in
your web browser.

For example:

- https://leantime.example.com
- http://localhost:8080

Use your actual Leantime address, including any
required port number.

You do not need to add any API paths to the address.

#### LEANTIME_PAT

The personal access token you created above.

Replace the example text with your actual token.

#### LEANTIME_INBOX

The name of the project where quick tasks should
be created by default.

You can use an existing project or create a new
project named Inbox through the Leantime web interface.

If you omit this setting, Leantime CLI will look for
a project named Inbox.

#### Save your configuration

To save the file in Nano:

1. Press Ctrl+O.
2. Press Enter to confirm the filename.
3. Press Ctrl+X to close the editor.

Finally, protect the configuration file:

```bash
chmod 600 ~/.config/leantime-cli/.env
```

This restricts read and write access to your own
user account.

Your configuration is now complete.

## Advanced installation and configuration

### Custom configuration location

Leantime CLI supports the XDG Base Directory standard.

If you have configured XDG_CONFIG_HOME with an absolute
path, use the following configuration file instead
of the default location described above:

```text
$XDG_CONFIG_HOME/leantime-cli/.env
```

Most users do not need to change this setting.

### Installation without pipx

Experienced Python users can install Leantime CLI
inside a standard virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
```

The installed commands are available while the
virtual environment is active.

The configuration file location remains the same.

## Further reading

- [Project README](../README.md)
- [CLI reference](cli-reference.md)
- [YAML format guide](yaml-format.md)
- [API reference](api-reference.md)
