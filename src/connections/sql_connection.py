"""
SQL Server Connection Wrapper.

Wraps the DatabaseConnection class so the application
uses a consistent connection interface.
"""

from src.database.connection import DatabaseConnection


class SQLConnection:
    """
    SQL Server connection wrapper.
    """

    def __init__(self):
        """
        Initialize SQL connection.
        """

        self.database = DatabaseConnection()

        self.connected = False


    def connect(self) -> bool:
        """
        Connect to SQL Server.
        """

        self.connected = self.database.connect()

        return self.connected


    def disconnect(self):
        """
        Dispose the SQLAlchemy engine.
        """

        if self.database.engine is not None:

            self.database.engine.dispose()

            self.database.engine = None

        self.connected = False


    def is_connected(self) -> bool:
        """
        Return connection status.
        """

        return self.connected


    def get_engine(self):
        """
        Return SQLAlchemy engine.
        """

        return self.database.get_engine()