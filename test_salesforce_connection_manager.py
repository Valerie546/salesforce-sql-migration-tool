"""
Test Salesforce Connection Manager.
"""

from src.connections.manager import ConnectionManager


def main():

    manager = ConnectionManager()


    print()

    print("Salesforce Connected")

    print("-------------------")

    print(
        manager.is_salesforce_connected()
    )


    print()

    print("Creating Salesforce Session")

    manager.connect_salesforce(
        "TEST_ACCESS_TOKEN",
        "https://example.salesforce.com"
    )


    print()

    print("Salesforce Connected")

    print("-------------------")

    print(
        manager.is_salesforce_connected()
    )


    connection = (
        manager.get_salesforce_connection()
    )


    print()

    print("Instance URL")

    print("------------")

    print(
        connection.get_instance_url()
    )


    manager.disconnect_salesforce()


    print()

    print("After Disconnect")

    print("----------------")

    print(
        manager.is_salesforce_connected()
    )


if __name__ == "__main__":

    main()