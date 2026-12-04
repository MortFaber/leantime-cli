# Copyright (c) 2026 MortFaber
# SPDX-License-Identifier: GPL-3.0-only

"""Shared configuration for the Leantime CLI and importer."""

import os
import tempfile
from pathlib import Path


def config_location():
    """Determine the user configuration file location."""

    config_home = Path(os.environ.get("XDG_CONFIG_HOME", ""))

    if not config_home.is_absolute():
        config_home = Path.home() / ".config"

    return config_home / "leantime-cli" / ".env"


def config_path():
    """Locate an existing user configuration file."""

    preferred = config_location()

    if preferred.is_file():
        return preferred

    raise FileNotFoundError(
        "Leantime configuration not found.\n\n"
        "Run 'lean setup' to configure your connection and inbox.\n\n"
        f"Expected configuration file:\n  {preferred}"
    )


def load_config():
    """Read and validate the Leantime configuration."""

    path = config_path()
    config = {}

    for number, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        if "=" not in line:
            raise ValueError(
                f"Invalid configuration entry on line {number}.\n\n"
                "Run 'lean setup' to reconfigure your connection.\n\n"
                f"Configuration file:\n  {path}"
            )

        key, value = line.split("=", 1)
        config[key.strip()] = value.strip()

    for key in ("LEANTIME_URL", "LEANTIME_PAT"):
        if not config.get(key):
            raise ValueError(
                f"Missing required configuration: {key}.\n\n"
                "Run 'lean setup' to reconfigure your connection.\n\n"
                f"Configuration file:\n  {path}"
            )

    config.setdefault("LEANTIME_INBOX", "Inbox")

    return config


def save_config(config, *, overwrite=False):
    """Validate and securely save the user configuration."""

    values = {
        "LEANTIME_URL": config.get("LEANTIME_URL"),
        "LEANTIME_PAT": config.get("LEANTIME_PAT"),
        "LEANTIME_INBOX": config.get("LEANTIME_INBOX", "Inbox"),
    }

    for key, value in values.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Missing or invalid configuration: {key}")

        if value.splitlines() != [value]:
            raise ValueError(f"Invalid multiline configuration: {key}")

        values[key] = value.strip()

    path = config_location()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)

    content = "".join(
        f"{key}={value}\n"
        for key, value in values.items()
    )

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".env-",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)

            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        if overwrite:
            os.replace(temporary_path, path)
        else:
            os.link(temporary_path, path)

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    return path
