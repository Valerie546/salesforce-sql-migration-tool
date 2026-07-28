"""
Test SQL Server metadata service.
"""

from src.database.metadata import DatabaseMetadataService


def main():
    """
    Test retrieving SQL Server tables.
    """

    metadata = DatabaseMetadataService()

    tables = metadata.get_tables()

    print()

    print("Tables found:")

    for table in tables:

        print(f"- {table}")


if __name__ == "__main__":
    main()