"""
Application configuration.

This module reads values from the .env file.
"""

import os

from dotenv import load_dotenv


load_dotenv()


class Config:
    """
    Provides application configuration.
    """

    @property
    def sql_driver(self):
        """
        Return SQL Server driver.
        """
        return os.getenv("SQL_DRIVER")

    @property
    def sql_server(self):
        """
        Return SQL Server name.
        """
        return os.getenv("SQL_SERVER")

    @property
    def database_name(self):
        """
        Return database name.
        """
        return os.getenv("DATABASE_NAME")

    @property
    def authentication(self):
        """
        Return authentication method.
        """
        return os.getenv("SQL_AUTH")