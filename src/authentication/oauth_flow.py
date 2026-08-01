"""
Salesforce SQL Migration Tool

Module:
    oauth_flow.py

Purpose:
    Coordinates the Salesforce OAuth authentication lifecycle.

Responsibilities:
    - Start browser authentication
    - Receive Salesforce authorization code
    - Exchange authorization code for tokens
    - Return authenticated session data

Does NOT:
    - Store tokens permanently
    - Call Salesforce APIs
    - Manage user interface
"""


from __future__ import annotations


from src.authentication.auth_config import AuthConfig
from src.authentication.browser_auth import BrowserAuthenticator
from src.authentication.oauth_client import OAuthClient



class OAuthFlow:
    """
    Salesforce OAuth 2.0 Authorization Code Flow.

    This class acts as the coordinator between:

        BrowserAuthenticator
                |
                |
        OAuthClient
                |
                |
        Salesforce OAuth Server

    """


    def __init__(
        self,
        config: AuthConfig
    ) -> None:
        """
        Initialize OAuth flow.

        Args:
            config:
                Salesforce authentication configuration.
        """


        self.config = config


        self.browser_authenticator = (
            BrowserAuthenticator(
                config
            )
        )


        self.oauth_client = (
            OAuthClient(
                config
            )
        )



    def authenticate(self) -> dict:
        """
        Execute complete Salesforce authentication.

        Process:

        1. Launch Salesforce browser login
        2. Receive authorization callback
        3. Exchange authorization code
           for access token

        Returns:
            Salesforce OAuth token response.

        """


        # --------------------------------------
        # Step 1
        # Browser authentication
        # --------------------------------------

        authorization_response = (
            self.browser_authenticator
            .authenticate()
        )


        # --------------------------------------
        # Step 2
        # Exchange code for tokens
        # --------------------------------------

        token_response = (
            self.oauth_client
            .exchange_authorization_code(

                code=
                    authorization_response[
                        "authorization_code"
                    ],


                redirect_uri=
                    authorization_response[
                        "redirect_uri"
                    ],


                code_verifier=
                    authorization_response[
                        "code_verifier"
                    ]
            )
        )


        return token_response