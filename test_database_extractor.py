"""
Test the Database Extraction Service.
"""

from src.database.extractor import DatabaseExtractor


def main():
    """
    Test extracting data from a SQL Server table.
    """

    extractor = DatabaseExtractor()

    results = extractor.extract_top_records(
        "Customers",
        5
    )

    print()

    print("Columns")

    print("-------")

    for column in results["columns"]:

        print(column)

    print()

    print("Rows Returned")

    print("-------------")

    print(results["row_count"])

    print()

    print("Records")

    print("-------")

    for row in results["rows"]:

        print(row)


if __name__ == "__main__":

    main()