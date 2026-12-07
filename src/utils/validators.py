"""
Input validators for names that end up in queries.
"""

import re


_SQL_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)?$")

_SF_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")

_SF_ID = re.compile(r"^[A-Za-z0-9]{15}([A-Za-z0-9]{3})?$")


def is_sql_identifier(name: str) -> bool:
    """
    Table or column name, optionally schema-qualified (dbo.Customers).
    """

    return bool(name and _SQL_IDENTIFIER.match(name))


def is_salesforce_name(name: str) -> bool:
    """
    Object or field API name (Account, Custom_Field__c).
    """

    return bool(name and _SF_NAME.match(name))


def is_salesforce_id(value: str) -> bool:

    return bool(value and _SF_ID.match(value))


def require_sql_identifier(name: str) -> str:

    if not is_sql_identifier(name):
        raise ValueError(f"Invalid SQL identifier: {name!r}")

    return name


def require_salesforce_name(name: str) -> str:

    if not is_salesforce_name(name):
        raise ValueError(f"Invalid Salesforce API name: {name!r}")

    return name
