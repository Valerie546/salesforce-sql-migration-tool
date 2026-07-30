"""
Test Salesforce OAuth Authentication Flow.
"""


from src.salesforce.auth import SalesforceAuth
from src.salesforce.callback_server import CallbackServer



def main():


    print()

    print(
        "Starting Salesforce authentication..."
    )


    # Create services

    auth = SalesforceAuth()

    callback_server = CallbackServer()



    try:

        # Authenticate

        session_data = auth.authenticate(
            callback_server
        )


        print()

        print(
            "Authentication Successful"
        )

        print(
            "------------------------"
        )


        print(
            session_data
        )


    except Exception as error:


        print()

        print(
            "Authentication Failed"
        )

        print(
            error
        )


    finally:

        callback_server.stop()



if __name__ == "__main__":

    main()