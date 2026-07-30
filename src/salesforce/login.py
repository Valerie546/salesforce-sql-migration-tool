"""
Salesforce Login Manager.

Controls the complete Salesforce authentication workflow.
"""


import webbrowser

from src.salesforce.auth import SalesforceAuth
from src.salesforce.callback_server import CallbackServer
from src.salesforce.session import SalesforceSession



class SalesforceLogin:
    """
    Salesforce authentication workflow manager.
    """


    def __init__(self):

        self.auth = SalesforceAuth()

        self.callback_server = CallbackServer()

        self.session = SalesforceSession()



    def login(self):
        """
        Authenticate user with Salesforce.

        Workflow:

        1. Start callback server
        2. Generate OAuth URL
        3. Open browser
        4. Receive authorization code
        5. Exchange code for token
        6. Create Salesforce session
        """


        print()

        print(
            "Starting Salesforce Login"
        )

        print(
            "-------------------------"
        )


        # Start localhost callback server

        redirect_uri = (
            self.callback_server.start()
        )


        print()

        print(
            "Callback URL:"
        )

        print(
            redirect_uri
        )


        # Generate OAuth URL

        authorization_url = (
            self.auth.build_authorization_url(
                redirect_uri
            )
        )


        print()

        print(
            "Opening Salesforce Login..."
        )


        webbrowser.open(
            authorization_url
        )


        # Wait for Salesforce redirect

        authorization_code = (
            self.callback_server.wait_for_code()
        )


        print()

        print(
            "Authorization code received."
        )


        # Exchange code for tokens

        token_response = (
            self.auth.exchange_code(
                authorization_code,
                redirect_uri
            )
        )


        # Create session

        self.session.create_session(

            access_token=
            token_response["access_token"],


            refresh_token=
            token_response.get(
                "refresh_token"
            ),


            instance_url=
            token_response["instance_url"],


            identity_url=
            token_response.get(
                "id"
            )

        )


        print()

        print(
            "Salesforce Connected ✓"
        )


        return self.session



    def logout(self):
        """
        Clear Salesforce session.
        """

        self.session.clear_session()


        print(
            "Salesforce session cleared."
        )