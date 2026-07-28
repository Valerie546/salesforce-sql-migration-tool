"""
Test the SQL Server connection manager.
"""

from src.database.connection import DatabaseConnection


def main():
    """
    Test connecting to SQL Server.
    """

    database = DatabaseConnection()

    result = database.connect()

    print()

    print(f"Connection Result: {result}")


if __name__ == "__main__":
    main()