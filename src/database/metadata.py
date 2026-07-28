"""
Database metadata service.

This module is responsible for discovering SQL Server metadata,
including tables, views, schemas, and columns.

Responsibilities:
    - Retrieve database tables
    - Retrieve database columns
    - Retrieve database views
    - Retrieve schemas

This module does not retrieve table data.
"""

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.database.connection import DatabaseConnection


class DatabaseMetadataService:
    """
    Service responsible for retrieving SQL Server metadata.
    """

    def __init__(self):
        """
        Initialize the metadata service.
        """

        self.database = DatabaseConnection()

        connected = self.database.connect()

        if not connected:

            raise RuntimeError(
                "Unable to connect to SQL Server."
            )

    def get_tables(self) -> list[str]:
        """
        Retrieve all user tables from SQL Server.

        Returns:
            list[str]:
                List of table names.
        """

        query = text(
            """
            SELECT name
            FROM sys.tables
            ORDER BY name;
            """
        )

        try:

            engine = self.database.get_engine()

            with engine.connect() as connection:

                result = connection.execute(query)

                tables = [
                    row.name
                    for row in result
                ]

            return tables

        except SQLAlchemyError as error:

            print()

            print("Unable to retrieve tables.")

            print(error)

            return []

    def get_columns(
        self,
        table_name: str
    ) -> list[str]:
        """
        Retrieve columns for a specific table.

        Parameters:
            table_name:
                Name of the table.

        Returns:
            list[str]:
                List of column names.
        """

        query = text(
            """
            SELECT
                c.name AS column_name

            FROM sys.columns c

            INNER JOIN sys.tables t

            ON c.object_id = t.object_id

            WHERE t.name = :table_name

            ORDER BY c.column_id;
            """
        )

        try:

            engine = self.database.get_engine()

            with engine.connect() as connection:

                result = connection.execute(
                    query,
                    {
                        "table_name": table_name
                    }
                )

                columns = [
                    row.column_name
                    for row in result
                ]

            return columns

        except SQLAlchemyError as error:

            print()

            print(
                "Unable to retrieve columns."
            )

            print(error)

            return []