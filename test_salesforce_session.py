"""
Test Salesforce Session Manager.
"""


from src.salesforce.session import SalesforceSession



def main():

    session = SalesforceSession()


    print()

    print("Initial Authentication Status")

    print("----------------------------")

    print(
        session.is_authenticated()
    )


    print()

    print("Creating Session")

    print("----------------")


    session.create_session(

        access_token="TEST_ACCESS_TOKEN",

        instance_url="https://myorg.salesforce.com",

        user_id="005XXXXXXXXXXXX"

    )


    print()

    print("Authentication Status")

    print("--------------------")

    print(
        session.is_authenticated()
    )


    print()

    print("Instance URL")

    print("------------")

    print(
        session.get_instance_url()
    )


    print()

    print("API Headers")

    print("-----------")

    print(
        session.get_headers()
    )


    print()

    print("Clearing Session")

    print("----------------")


    session.clear_session()


    print()

    print("After Logout")

    print("-----------")

    print(
        session.is_authenticated()
    )



if __name__ == "__main__":

    main()