########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Resolve physical data locations.
#
########################################################################

"""Resolve logical locations against environment infrastructure."""


def file(storage_root: str, location: str) -> str:
    """Resolve a relative storage location against its storage root."""
    return f"{storage_root.rstrip('/')}/{location}"


def table(catalog: str, location: str) -> str:
    """Resolve a logical table location against its catalog."""
    return f"{catalog}.{location}"
