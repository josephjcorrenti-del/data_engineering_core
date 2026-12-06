# Source File Templates

These templates implement Decision 024 - Comments and
Documentation Standards.

## Python

```python
########################################################################
#
# Author:              jcorrenti
# Initialization Date: YYYYMMDD
# Description:         Concise file purpose.
#
########################################################################
```

## SQL

```sql
------------------------------------------------------------------------
--
-- Author:              jcorrenti
-- Initialization Date: YYYYMMDD
-- Description:         Concise file purpose.
--
------------------------------------------------------------------------
```

## Significant Inline Changes

Python:

```python
# jcorrenti - YYYYMMDD - Reason for significant change.
```

SQL:

```sql
-- jcorrenti - YYYYMMDD - Reason for significant change.
```

## Usage

- Preserve original author and initialization date.
- Use concise file descriptions.
- Explain reasoning rather than restating code.
- Retain appropriate Python docstrings.
- Do not introduce comments into standard JSON.
- Do not maintain per-file change logs.
- Use Git as the authoritative modification history.
