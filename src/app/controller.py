"""
Application controller for Salesforce SQL Migration Tool.

Responsibilities:
    - Coordinate application services
    - Initialize authentication
    - Register OAuth protocol handler

Does NOT:
    - Handle OAuth logic directly
    - Exchange tokens
    - Call Salesforce APIs
"""

from src.app.services import ApplicationService

from src.authentication.auth_service import (
    AuthenticationService
)

from src.authentication.protocol_handler import (
    ProtocolHandler
)


class ApplicationController:
    """
    Main application controller.
    """


    def __init__(self):

        self.service = ApplicationService()

        self.authentication = (
            AuthenticationService()
        )


        self.register_protocol()



    def register_protocol(self):
        """
        Register Windows OAuth callback protocol.
        """

        ProtocolHandler.register()



    def login_salesforce(self):
        """
        Start Salesforce authentication flow.
        """

        return (
            self.authentication
            .login()
        )



    def handle_navigation_selection(
        self,
        item_name
    ):
        """
        Handle navigation selection.
        """

        message = (
            self.service
            .test_service()
        )


        print(
            f"Selected: {item_name}"
        )


        print(
            message
        )