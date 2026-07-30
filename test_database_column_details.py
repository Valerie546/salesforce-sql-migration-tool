"""
Test SQL Server detailed column discovery.
"""

from src.database.metadata import DatabaseMetadataService


def main():
    """
    Test column metadata retrieval.
    """

    metadata = DatabaseMetadataService()


    columns = metadata.get_column_details(
        "Customers"
    )


    print()

    print(
        "Column Details:"
    )


    for column in columns:

        print()

        print(
            "Name:",
            column["name"]
        )

        print(
            "Data Type:",
            column["data_type"]
        )

        print(
            "Maximum Length:",
            column["max_length"]
        )

        print(
            "Nullable:",
            column["nullable"]
        )


if __name__ == "__main__":

    main()