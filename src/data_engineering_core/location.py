########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Resolve physical data locations.
#
########################################################################

"""Resolve logical locations against environment infrastructure."""

from data_engineering_core.application_logging import instrument


@instrument()
def file(storage_root: str, location: str) -> str:
    """Resolve a relative storage location against its storage root."""
    return f"{storage_root.rstrip('/')}/{location}"


@instrument()
def table(catalog: str, location: str) -> str:
    """Resolve a logical table location against its catalog."""
    return f"{catalog}.{location}"
