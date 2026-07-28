"""
Database metadata service.

This module is responsible for discovering SQL Server metadata,
including tables, views, schemas, and columns.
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