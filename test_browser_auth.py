"""
Test Salesforce browser authentication.
"""


from src.salesforce.browser_auth import SalesforceBrowserAuth



def main():

    print()

    print(
        "Salesforce Browser Authentication"
    )

    print(
        "--------------------------------"
    )


    auth = SalesforceBrowserAuth()


    session = auth.login()


    print()

    print(
        "Connected Successfully"
    )

    print(
        "---------------------"
    )


    print(
        "Instance URL:",
        session.instance_url
    )


    print(
        "User ID:",
        session.user_id
    )


    print(
        "Organization:",
        session.organization_id
    )



if __name__ == "__main__":

    main()