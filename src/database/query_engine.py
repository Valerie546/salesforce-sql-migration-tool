"""
SQL Query Engine.

Executes SQL queries and returns structured results.
"""

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.database.connection import DatabaseConnection


class DatabaseQueryEngine:
    """
    Executes SQL queries against SQL Server.
    """

    def __init__(self):
        """
        Initialize the query engine.
        """

        self.database = DatabaseConnection()

    def execute_query(self, query: str) -> dict:
        """
        Execute a SQL query.

        Parameters
        ----------
        query : str
            SQL query to execute.

        Returns
        -------
        dict
            Dictionary containing:

            columns
            rows
            row_count
        """

        if not self.database.connect():

            return {
                "columns": [],
                "rows": [],
                "row_count": 0
            }

        try:

            with self.database.engine.connect() as connection:

                result = connection.execute(
                    text(query)
                )

                columns = list(
                    result.keys()
                )

                rows = result.fetchall()

                return {

                    "columns": columns,

                    "rows": rows,

                    "row_count": len(rows)

                }

        except SQLAlchemyError as error:

            print(error)

            return {

                "columns": [],

                "rows": [],

                "row_count": 0

            }