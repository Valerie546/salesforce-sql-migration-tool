"""
Database connection manager for SQL Server.

This module is responsible only for creating and managing
connections to SQL Server.
"""

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from config.settings import Config


class DatabaseConnection:
    """
    Creates and manages SQL Server database connections.
    """

    def __init__(self):
        """
        Initialize the database connection manager.
        """

        self.config = Config()

        self.engine: Engine | None = None

    def _build_connection_string(self) -> str:
        """
        Build the SQLAlchemy connection string.

        Returns:
            str: SQLAlchemy connection string.
        """

        return (
            "mssql+pyodbc://@"
            f"{self.config.sql_server}/"
            f"{self.config.database_name}"
            f"?driver={self.config.sql_driver}"
            "&trusted_connection=yes"
        )

    def connect(self) -> bool:
        """
        Create a SQL Server connection.

        Returns:
            bool:
                True if connection succeeds.
                False otherwise.
        """

        try:

            connection_string = self._build_connection_string()

            self.engine = create_engine(connection_string)

            with self.engine.connect():

                print("✓ Connected successfully.")

            return True

        except SQLAlchemyError as error:

            print()

            print("Connection failed.")

            print(error)

            return False

    def get_engine(self) -> Engine:
        """
        Return the SQLAlchemy engine.

        Returns:
            Engine:
                SQLAlchemy Engine object.

        Raises:
            RuntimeError:
                If a connection has not been established.
        """

        if self.engine is None:

            raise RuntimeError(
                "Database connection has not been established."
            )

        return self.engine