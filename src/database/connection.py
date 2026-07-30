"""
Database connection manager for SQL Server.

This module is responsible for:

- Reading database configuration
- Building the SQLAlchemy connection string
- Creating and managing the SQLAlchemy Engine
"""

from urllib.parse import quote_plus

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

        Returns
        -------
        str
            SQLAlchemy connection string.
        """

        if not self.config.sql_driver:
            raise ValueError(
                "DB_DRIVER is missing from the .env file."
            )

        if not self.config.sql_server:
            raise ValueError(
                "DB_SERVER is missing from the .env file."
            )

        if not self.config.database_name:
            raise ValueError(
                "DB_NAME is missing from the .env file."
            )

        driver = quote_plus(
            self.config.sql_driver
        )

        trusted_connection = (
            self.config.authentication
            or "yes"
        )

        encrypt = (
            "yes"
            if self.config.encrypt_connection
            else "no"
        )

        trust_certificate = (
            "yes"
            if self.config.trust_server_certificate
            else "no"
        )

        connection_string = (
            f"mssql+pyodbc://@"
            f"{self.config.sql_server}/"
            f"{self.config.database_name}"
            f"?driver={driver}"
            f"&trusted_connection={trusted_connection}"
            f"&Encrypt={encrypt}"
            f"&TrustServerCertificate={trust_certificate}"
        )

        return connection_string


    def connect(self) -> bool:
        """
        Connect to SQL Server.

        Returns
        -------
        bool
            True if successful.
        """

        try:

            connection_string = (
                self._build_connection_string()
            )

            print()

            print("Connection String")

            print("-----------------")

            print(connection_string)

            print()

            self.engine = create_engine(
                connection_string,
                pool_pre_ping=True,
                future=True
            )

            with self.engine.connect():
                pass

            print("✓ Connected successfully.")

            return True

        except (
            SQLAlchemyError,
            ValueError
        ) as error:

            print()

            print("Connection failed.")

            print(error)

            return False


    def disconnect(self):
        """
        Dispose the SQLAlchemy engine.
        """

        if self.engine is not None:

            self.engine.dispose()

            self.engine = None

            print()

            print("✓ SQL Server disconnected.")


    def is_connected(self) -> bool:
        """
        Determine whether the SQLAlchemy engine exists.

        Returns
        -------
        bool
        """

        return self.engine is not None


    def get_engine(self) -> Engine:
        """
        Return the SQLAlchemy Engine.

        Returns
        -------
        Engine

        Raises
        ------
        RuntimeError
            If a connection has not been established.
        """

        if self.engine is None:

            raise RuntimeError(
                "Database connection has not been established."
            )

        return self.engine