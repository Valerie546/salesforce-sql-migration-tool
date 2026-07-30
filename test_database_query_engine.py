"""
Test SQL Query Engine.
"""

from src.database.query_engine import DatabaseQueryEngine


def main():
    """
    Execute a SQL query.
    """

    engine = DatabaseQueryEngine()

    query = """
    SELECT *
    FROM Customers;
    """

    results = engine.execute_query(query)

    print()

    print("Columns")

    print("-------")

    for column in results["columns"]:

        print(column)

    print()

    print("Row Count")

    print("---------")

    print(results["row_count"])

    print()

    print("Rows")

    print("----")

    for row in results["rows"]:

        print(row)


if __name__ == "__main__":

    main()