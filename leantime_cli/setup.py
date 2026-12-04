# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Interactive first-time setup for Leantime CLI."""

import warnings
from getpass import getpass, GetPassWarning
from urllib.parse import urlsplit

import requests

from .leantime_api import Leantime, LeantimeError
from .leantime_config import config_location, save_config


def validate_url(value):
    """Validate and normalise a Leantime base URL."""

    url = value.strip().rstrip("/")

    message = (
        "Enter a valid Leantime address, including "
        "http:// or https://."
    )

    if any(char.isspace() for char in url):
        raise ValueError(message)

    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError:
        raise ValueError(message) from None

    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError(message)

    if port == 0:
        raise ValueError(message)

    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Do not include login credentials in the URL.")

    if "?" in url or "#" in url:
        raise ValueError(
            "Use the Leantime base address without a query or fragment."
        )

    if parsed.path.endswith("/api/jsonrpc"):
        raise ValueError(
            "Use your Leantime web address without /api/jsonrpc."
        )

    return url


def prompt_url():
    """Ask for the user's Leantime address."""

    print()
    print("Enter the address you normally use to access Leantime.")
    print("For example: https://leantime.example.com")
    print()

    while True:
        try:
            url = validate_url(input("Leantime URL: "))
        except ValueError as exc:
            print(exc)
            continue

        if urlsplit(url).scheme == "http":
            print()
            print("This address uses HTTP rather than HTTPS.")
            print("Your connection will not be encrypted by HTTP itself.")
            print("Only continue if you trust your connection.")

            answer = input("Continue using HTTP? [y/N]: ")

            if answer.strip().lower() not in {"y", "yes"}:
                continue

        return url


def prompt_token():
    """Accept a personal access token without displaying it."""

    print()
    print("Leantime CLI needs a personal access token.")
    print()
    print("To create one in Leantime:")
    print("  1. Click your user icon in the top-right corner.")
    print("  2. Select Settings.")
    print("  3. Select Personal Access Token under Account Settings.")
    print("  4. Click Create Token.")
    print("  5. Give it a name, such as Leantime CLI.")
    print("  6. Click Create Token and copy the displayed token.")
    print()
    print("The token will not be displayed again in Leantime.")
    print("Keep it somewhere safe.")
    print()
    print("Paste your token below and press Enter.")
    print("Nothing will appear as you type or paste it.")
    print()

    while True:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", GetPassWarning)
                token = getpass("Personal access token: ").strip()
        except GetPassWarning:
            raise RuntimeError(
                "Secure token input is unavailable. "
                "Please run setup in an interactive terminal."
            ) from None

        if token and len(token.splitlines()) == 1:
            return token

        print("Please enter a valid, non-empty personal access token.")


def prompt_credentials():
    """Collect connection settings without saving them."""

    return {
        "LEANTIME_URL": prompt_url(),
        "LEANTIME_PAT": prompt_token(),
    }


class ConnectionCheckError(Exception):
    """A user-friendly connection verification error."""


def verify_connection(config):
    """Verify credentials without saving configuration."""

    api = Leantime(config=config)
    connected = False

    try:
        projects = api.projects()
        connected = True
        return api, projects

    except requests.exceptions.HTTPError as exc:
        status = (
            exc.response.status_code
            if exc.response is not None
            else None
        )

        if status in {401, 403}:
            message = (
                "Access denied. Check your personal access "
                "token and account permissions."
            )
        elif status == 404:
            message = (
                "The Leantime API could not be found. "
                "Check your Leantime address."
            )
        elif status == 429:
            message = (
                "Too many requests. Please try again later."
            )
        elif status is not None and status >= 500:
            message = (
                "The Leantime server reported an error. "
                "Check that your installation is working."
            )
        else:
            message = "The server rejected the connection."

        raise ConnectionCheckError(message) from None

    except requests.exceptions.SSLError:
        raise ConnectionCheckError(
            "Could not verify the server's SSL certificate. "
            "Check your Leantime HTTPS configuration."
        ) from None

    except requests.exceptions.Timeout:
        raise ConnectionCheckError(
            "The connection timed out. "
            "Check that Leantime is running and accessible."
        ) from None

    except requests.exceptions.ConnectionError:
        raise ConnectionCheckError(
            "Could not reach Leantime. "
            "Check your address and network connection."
        ) from None

    except (LeantimeError, requests.exceptions.RequestException,
            ValueError):
        raise ConnectionCheckError(
            "Could not retrieve your projects. "
            "Check your Leantime address, personal access "
            "token and account permissions."
        ) from None

    finally:
        if not connected:
            api.session.close()


def connect_interactively():
    """Collect and verify credentials, with optional retry."""

    while True:
        config = prompt_credentials()

        print()
        print("Connecting to Leantime...", flush=True)

        try:
            api, projects = verify_connection(config)
        except ConnectionCheckError as exc:
            print(f"Connection failed: {exc}")
            print()
            answer = input("Try again? [y/N]: ")

            if answer.strip().lower() not in {"y", "yes"}:
                print("Setup cancelled. No configuration saved.")
                return None

            continue

        print("Connection successful!")
        print(f"Found {len(projects)} accessible projects.")

        return config, api, projects


class SetupCancelled(Exception):
    """The user chose to cancel setup."""


def confirm_cancel():
    """Ask the user to confirm cancellation."""

    print()
    print("Cancel setup?")
    print()
    print("Your unsaved progress will be lost.")
    print("Any previously saved configuration will remain unchanged.")
    print()

    answer = input("Are you sure you want to cancel? [y/N]: ")

    if answer.strip().lower() in {"y", "yes"}:
        raise SetupCancelled()


def select_existing_inbox(projects):
    """Choose an existing project as the inbox."""

    projects = sorted(
        projects,
        key=lambda project: (
            project["name"].casefold() != "inbox",
            project["name"].casefold(),
        ),
    )

    inbox_matches = [
        number
        for number, project in enumerate(projects, start=1)
        if project["name"].casefold() == "inbox"
    ]

    default = inbox_matches[0] if len(inbox_matches) == 1 else None

    print()
    print("Select an existing project")
    print("==========================")
    print()

    for number, project in enumerate(projects, start=1):
        recommended = " (recommended)" if number == default else ""

        print(
            f"  {number}. {project['name']} "
            f"[#{project['id']}]{recommended}"
        )

    print()
    print("  b. Go back")
    print("  q. Cancel setup")
    print()

    prompt = (
        f"Select a project [{default}]: "
        if default is not None
        else "Select a project: "
    )

    while True:
        answer = input(prompt).strip().lower()

        if answer == "b":
            return None

        if answer == "q":
            confirm_cancel()
            continue

        if not answer and default is not None:
            return projects[default - 1]

        try:
            selection = int(answer)
        except ValueError:
            print("Please select a project from the list.")
            continue

        if 1 <= selection <= len(projects):
            return projects[selection - 1]

        print("Please select a project from the list.")


def configure_new_inbox(projects):
    """Collect details for a new inbox project."""

    existing_names = {
        project["name"].strip().casefold()
        for project in projects
    }

    default = "Inbox" if "inbox" not in existing_names else None

    print()
    print("Create your inbox project")
    print("=========================")
    print()
    print("You can give your inbox any name you like.")
    print("For example: Inbox, Quick Tasks or Personal Tasks.")
    print()
    print("  b. Go back")
    print("  q. Cancel setup")
    print()

    prompt = (
        f"Project name [{default}]: "
        if default is not None
        else "Project name: "
    )

    while True:
        name = input(prompt).strip()

        if name.lower() == "b":
            return None

        if name.lower() == "q":
            confirm_cancel()
            continue

        if not name and default is not None:
            name = default

        if not name:
            print("Please enter a project name.")
            continue

        if name.casefold() in existing_names:
            print("A project with that name already exists.")
            print("Please choose another name.")
            continue

        print()
        print("You can add a description for your project.")
        print("Press Enter to leave it empty.")
        print("Enter b to change the name or q to cancel.")

        while True:
            description = input("Description (optional): ").strip()

            if description.lower() == "b":
                break

            if description.lower() == "q":
                confirm_cancel()
                continue

            return {
                "id": None,
                "name": name,
                "description": description,
            }


def select_inbox(projects):
    """Guide the user through inbox configuration."""

    default = "1" if projects else "2"

    while True:
        print()
        print("Configure your inbox")
        print("====================")
        print()
        print("Your inbox is where new tasks are added when you")
        print("use lean add without specifying a project.")
        print()
        print("  1. Select an existing project")
        print("  2. Create a new project")
        print()
        print("  q. Cancel setup")
        print()

        if not projects:
            print("No existing projects found. Create a new project")
            print("to use as your inbox.")
            print()

        answer = input(
            f"Select an option [{default}]: "
        ).strip().lower() or default

        if answer == "q":
            confirm_cancel()
            continue

        if answer == "1":
            if not projects:
                print("There are no existing projects to select.")
                continue

            selected = select_existing_inbox(projects)

        elif answer == "2":
            selected = configure_new_inbox(projects)

        else:
            print("Please select option 1, 2 or q.")
            continue

        if selected is not None:
            return selected


def review_configuration(config, project, *, replacing=False):
    """Review the proposed configuration before making changes."""

    new_project = project["id"] is None

    print()
    print("Review your configuration")
    print("=========================")
    print()
    print(f"Leantime address: {config['LEANTIME_URL']}")
    print("Authentication:   Verified")

    if new_project:
        print(f"Inbox project:    {project['name']} (new project)")
        print(f"Description:      {project.get('description') or 'Not set'}")
    else:
        print(f"Inbox project:    {project['name']} [#{project['id']}]")

    print()
    print("The following changes will be made:")
    print()

    if new_project:
        print(f"  - Create the {project['name']} project.")

    if replacing:
        print("  - Replace your existing connection settings.")
    else:
        print("  - Save your connection settings.")

    print()
    print("  y. Save and finish setup")
    print("  b. Go back to inbox configuration")
    print("  q. Cancel setup")
    print()

    while True:
        answer = input("Select an option: ").strip().lower()

        if answer in {"y", "yes"}:
            return True

        if answer == "b":
            return False

        if answer == "q":
            confirm_cancel()
            continue

        print("Please select y, b or q.")


def run_setup():
    """Run the complete interactive setup wizard."""

    api = None
    phase = "preparing"
    created_id = None

    try:
        path = config_location()
        replacing = path.exists() or path.is_symlink()

        print()
        print("Welcome to Leantime CLI")
        print("======================")
        print()
        print("This guide will connect Leantime CLI to your account.")
        print("You can press Ctrl+C at any time to stop setup.")

        if replacing:
            if not path.is_file():
                print("The configuration location is not a regular file.")
                return 1

            print()
            print("You already have a saved configuration.")
            print()
            print("You can use setup to change your connection or inbox.")
            print("Your existing settings will remain unchanged until")
            print("you confirm your new configuration.")
            print()

            answer = input("Continue with setup? [y/N]: ")

            if answer.strip().lower() not in {"y", "yes"}:
                raise SetupCancelled()

        connection = connect_interactively()

        if connection is None:
            return 0

        config, api, projects = connection

        while True:
            project = select_inbox(projects)

            if review_configuration(
                config,
                project,
                replacing=replacing,
            ):
                break

        if project["id"] is None:
            phase = "creating"

            print()
            print("Creating your inbox project...", flush=True)

            created_id = api.create_project(
                project["name"],
                project.get("description", ""),
            )

            project_id = created_id

            print(f"Created project #{project_id}: {project['name']}")

        else:
            project_id = project["id"]

        settings = dict(
            config,
            LEANTIME_INBOX=str(project_id),
        )

        phase = "saving"

        print()
        print("Saving your configuration...")

        saved_path = save_config(
            settings,
            overwrite=replacing,
        )

        phase = "complete"

        print()
        print("Setup complete!")
        print("===============")
        print()
        print(f"Configuration saved to: {saved_path}")
        print(f"Default inbox: {project['name']} [#{project_id}]")
        print()
        print("You're ready to use Leantime CLI.")
        print()
        print("Try these commands to get started:")
        print()
        print("  lean projects              View your projects")
        print("  lean inbox                 View your inbox")
        print('  lean add "My first task"    Create a task')
        print("  lean --help                Explore available commands")

        return 0

    except SetupCancelled:
        print()
        print("Setup cancelled. No changes made.")
        return 0

    except (KeyboardInterrupt, EOFError) as exc:
        print()

        if phase in {"creating", "saving", "complete"}:
            print("Setup interrupted while applying changes.")
            print("Check your projects and configuration before retrying.")
        else:
            print("Setup interrupted. No changes made.")

        return 130 if isinstance(exc, KeyboardInterrupt) else 1

    except Exception:
        print()

        if phase == "creating":
            print("Could not confirm creation of the inbox project.")
            print("No new configuration was saved.")
            print("Check your Leantime projects before trying again.")

        elif phase == "saving":
            print("Could not save your configuration.")
            print("Check the configuration directory and permissions.")

            if created_id is not None:
                print(f"Project #{created_id} was created successfully.")
                print("Run setup again and select the existing project.")

        else:
            print("Setup could not be completed.")
            print("Check your settings and try again.")

        return 1

    finally:
        if api is not None:
            api.session.close()
