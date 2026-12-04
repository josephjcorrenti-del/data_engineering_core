# Environment Configuration

## Purpose

Environment configuration determines where pipeline processing occurs,
independently of what processing the pipeline performs.

The consuming project owns its environment names and configuration values.
The core provides reusable environment selection and configuration resolution.

## Configuration Organization

The recommended consuming project structure is:

    config/
        environments/
            dev.json
            prod.json
        pipelines/

Environment names are derived from JSON configuration filenames.

The core does not require specific environment names.

## Public Interfaces

### resolve_environment

    resolve_environment(environment, available_environments) -> str

Validates an explicitly selected environment against a collection
of available environment names.

- Environment names are case-sensitive.
- Missing, empty and whitespace-only selections are rejected.
- Unknown environments are rejected.
- No environment is selected automatically.
- Invalid selections raise ValueError.

### resolve_environment_config

    resolve_environment_config(environment, config_directory) -> Path

Discovers available JSON configuration files within the supplied
directory and resolves the selected environment configuration.

- Returns an absolute pathlib.Path.
- Rejects missing or unknown environment selections.
- Raises FileNotFoundError if the configuration directory does not exist.
- Ignores non-JSON files and directories.
- Excludes symbolic links resolving outside the configuration directory.
- Does not read, parse or validate JSON contents.

## Usage

    from data_engineering_core.environment import (
        resolve_environment_config,
    )

    config_path = resolve_environment_config(
        "dev",
        "config/environments",
    )

The configuration directory is supplied by the consuming application.
Relative directory paths are resolved against the current working directory.

## Responsibility Boundaries

The core owns:

- Environment selection.
- Configuration file discovery.
- Configuration path resolution.

The consuming project owns:

- Environment names.
- Configuration directory locations.
- Environment-specific configuration values.
- Explicit environment selection at execution time.

JSON loading and content validation are separate core responsibilities.

## Governing Decisions

- Decision 005 - Core and domain project separation.
- Decision 008 - Engineering quality.
- Decision 013 - Automated testing standards.
- Decision 014 - Environment configuration.
