"""
Salesforce Browser Authentication.

Handles the complete browser login workflow
and creates an authenticated Salesforce session.
"""


import webbrowser


from src.salesforce.auth import SalesforceAuth
from src.salesforce.callback_server import CallbackServer
from src.salesforce.session import SalesforceSession
from src.salesforce.token_manager import TokenManager



class SalesforceBrowserAuth:
    """
    Salesforce browser login service.
    """



    def __init__(self):

        self.auth = SalesforceAuth()

        self.callback_server = CallbackServer()

        self.session = SalesforceSession()

        self.token_manager = TokenManager(
            ".cache/salesforce_session.json"
        )



    def login(self):
        """
        Execute Salesforce login.
        """


        redirect_uri = (
            self.callback_server.start()
        )


        try:

            login_url = (
                self.auth.build_authorization_url(
                    redirect_uri
                )
            )


            print()

            print(
                "Opening Salesforce Login..."
            )


            print()

            print(
                login_url
            )


            webbrowser.open(
                login_url
            )


            authorization_code = (
                self.callback_server.wait_for_code()
            )


            response = (
                self.auth.exchange_code(
                    authorization_code,
                    redirect_uri
                )
            )


            self.session.create_session(
                **response
            )


            self.token_manager.save(
                self.session
            )


            return self.session



        finally:

            self.callback_server.stop()
