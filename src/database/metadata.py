"""
Database metadata service.

This module is responsible for discovering
SQL Server database structure.

Responsibilities:

- Retrieve tables
- Retrieve columns
- Retrieve detailed column metadata

It does not retrieve business data.
"""

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.database.connection import DatabaseConnection


class DatabaseMetadataService:
    """
    Service responsible for SQL Server metadata discovery.
    """

    def __init__(self):
        """
        Initialize metadata service.
        """

        self.database = DatabaseConnection()

        connected = self.database.connect()

        if not connected:

            raise RuntimeError(
                "Unable to connect to SQL Server."
            )


    def get_tables(self) -> list[str]:
        """
        Retrieve all tables.

        Returns:
            list[str]:
                Table names.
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

                result = connection.execute(
                    query
                )

                tables = [
                    row.name
                    for row in result
                ]

            return tables


        except SQLAlchemyError as error:

            print(
                "Unable to retrieve tables."
            )

            print(error)

            return []


    def get_columns(
        self,
        table_name: str
    ) -> list[str]:
        """
        Retrieve column names.

        Parameters:
            table_name:
                SQL Server table name.

        Returns:
            list[str]:
                Column names.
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

            print(
                "Unable to retrieve columns."
            )

            print(error)

            return []


    def get_column_details(
        self,
        table_name: str
    ) -> list[dict]:
        """
        Retrieve detailed metadata
        about table columns.

        Parameters:
            table_name:
                SQL Server table name.

        Returns:
            list[dict]:
                Column metadata.
        """

        query = text(
            """
            SELECT

                c.name AS column_name,

                ty.name AS data_type,

                c.max_length,

                c.is_nullable


            FROM sys.columns c


            INNER JOIN sys.tables t

                ON c.object_id = t.object_id


            INNER JOIN sys.types ty

                ON c.user_type_id = ty.user_type_id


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


                columns = []


                for row in result:

                    column = {

                        "name": row.column_name,

                        "data_type": row.data_type,

                        "max_length": row.max_length,

                        "nullable": row.is_nullable

                    }


                    columns.append(
                        column
                    )


            return columns


        except SQLAlchemyError as error:

            print(
                "Unable to retrieve column details."
            )

            print(error)

            return []