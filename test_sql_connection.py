"""
Test SQL Connection Wrapper.
"""

from src.connections.sql_connection import SQLConnection


def main():
    """
    Test SQL connection wrapper.
    """

    sql = SQLConnection()

    print()

    print("Connecting...")

    print()

    result = sql.connect()

    print("Connected:", result)

    print()

    print("Connection Status:")

    print(sql.is_connected())

    sql.disconnect()

    print()

    print("After Disconnect:")

    print(sql.is_connected())


if __name__ == "__main__":

    main()