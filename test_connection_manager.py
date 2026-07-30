"""
Test Enterprise Connection Manager.
"""

from src.connections.manager import ConnectionManager


def main():

    manager = ConnectionManager()


    print()

    print("SQL Connection Status")

    print("--------------------")

    print(
        manager.is_sql_connected()
    )


    print()

    print("Connecting SQL Server...")

    result = manager.connect_sql()


    print()

    print(
        "Connection Result:",
        result
    )


    print()

    print("SQL Connection Status")

    print("--------------------")

    print(
        manager.is_sql_connected()
    )


    print()

    print("Testing Engine Access")

    print("--------------------")

    engine = manager.get_sql_engine()

    print(
        type(engine)
    )


    manager.disconnect_all()


    print()

    print("After Disconnect")

    print("----------------")

    print(
        manager.is_sql_connected()
    )


if __name__ == "__main__":

    main()