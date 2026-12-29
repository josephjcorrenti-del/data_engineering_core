# Developer Setup and Distribution

This guide is for contributors to core, not consumers installing a
released wheel. Python 3.12 is the CI baseline; package metadata permits
Python 3.12 or later. Linux, Windows and macOS are development targets.
Use any IDE or shell. Local Spark is optional for unit tests.

## Local Installation

Clone the core repository using its GitHub repository URL.

```bash
git clone <repository-url>
cd data_engineering_core
```

Create a Python virtual environment.

### Linux and macOS

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the core and its development dependencies.

```bash
python -m pip install -e ".[dev]"
python -m pip check
```

Verify the installed package.

```bash
python -c "import data_engineering_core"
python -c "from importlib.metadata import version; print(version('data-engineering-core'))"
```

An editable installation allows local source changes
to be available without reinstalling the package. A shared parent-project
virtual environment is also valid; activate that environment instead of
creating a repository-local one if it is your established workflow.

## Automated Testing

From the core repository, run:

```bash
python -m pytest -q --ignore=tests/integration
```

For optional local Spark integration testing, install the spark extra
and use a compatible Java environment:

```bash
python -m pip install -e '.[dev,spark]'
python -m pytest -q tests/integration
```

The two suites passed 607 and 16 tests respectively on 28-Dec-2026
(core commit 180f116).

Unit tests verify public interfaces, configuration behavior,
processing coordination and relevant failure conditions.

Databricks integration testing verifies actual platform
behavior and data processing.

Passing local unit tests does not replace platform
integration testing.

## Continuous integration

The repository workflow .github/workflows/ci.yml defines an OS matrix
for ubuntu-latest, windows-latest and macos-latest using Python 3.12.
It installs the dev extra, checks dependencies and runs pytest. The
optional Spark integration suite is skipped when PySpark is absent.
A configured matrix is not evidence of a green run on every operating
system; Windows and macOS verification remain open in the roadmap.

Use UTF-8 and LF source files. Follow [Source Templates](source-templates.md)
and review [Architectural Decisions](decisions.md) before making changes.
Do not commit virtual environments or credentials.

## Build and verify a distributable wheel

From the intended checked-out revision, with a Python environment active:

```bash
git status --short
git rev-parse HEAD
python -m pip wheel --no-deps --wheel-dir dist .
```

Keep the exact source revision and wheel checksum with the artifact.
Use a new virtual environment for verification (do not reuse an editable
installation):

```bash
python3.12 -m venv /tmp/core-wheel-verify
/tmp/core-wheel-verify/bin/python -m pip install --no-deps dist/data_engineering_core-0.1.0-py3-none-any.whl
/tmp/core-wheel-verify/bin/python -m pip check
/tmp/core-wheel-verify/bin/python -c "from data_engineering_core import pipeline, read, write, provenance; from importlib.metadata import version; print(version('data-engineering-core'))"
```

On Windows, use py -3.12 -m venv with a fresh directory and its
Scripts/python.exe instead. Adjust the filename to the actual built
wheel and choose a new verification directory each time. On Linux,
sha256sum can calculate its checksum; on macOS use shasum -a 256, and on
Windows PowerShell use Get-FileHash -Algorithm SHA256.

On 29-Dec-2026, a wheel from core commit aa8d0c5 (version 0.1.0) was
built and installed in a clean virtual environment; pip check and
public import verification passed. This verifies packaging, not a
runtime Spark installation or a publication to a package registry.
Version 0.1.0 alone does not identify all development revisions.

## Contributor verification

Run unit tests, optional local Spark integration tests, and relevant
Databricks integration scenarios before closing verification items.
Check documentation examples against the implementation and the
supported compute. Update decisions when architecture changes, and
mark roadmap items complete only with evidence.
