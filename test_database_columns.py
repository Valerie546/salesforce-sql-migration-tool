"""
Test SQL Server column discovery.
"""

from src.database.metadata import DatabaseMetadataService


def main():
    """
    Test retrieving columns.
    """

    metadata = DatabaseMetadataService()

    columns = metadata.get_columns(
        "Customers"
    )

    print()

    print("Columns found:")

    for column in columns:

        print(
            f"- {column}"
        )


if __name__ == "__main__":
    main()