"""
Database extraction service.

Responsible for extracting data from SQL Server tables.
"""

from sqlalchemy import text

from src.database.connection import DatabaseConnection


class DatabaseExtractor:
    """
    Extracts records from SQL Server.
    """

    def __init__(self):
        """
        Initialize extractor.
        """

        self.database = DatabaseConnection()

    def extract_table(self, table_name):
        """
        Extract all records from a SQL Server table.

        Returns:
            list:
                List of dictionaries.
        """

        if not self.database.connect():

            return []

        query = text(
            f"""
            SELECT *
            FROM {table_name}
            """
        )

        records = []

        with self.database.engine.connect() as connection:

            result = connection.execute(query)

            columns = result.keys()

            for row in result:

                record = dict(
                    zip(
                        columns,
                        row
                    )
                )

                records.append(record)

        return records