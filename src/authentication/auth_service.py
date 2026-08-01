"""
Salesforce SQL Migration Tool

Module:
    auth_service.py

Purpose:
    Application authentication service.

Responsibilities:
    - Start authentication flow
    - Manage application session
    - Logout

Does NOT:
    - Generate PKCE
    - Build OAuth URLs
    - Exchange authorization codes
"""


from __future__ import annotations


from src.authentication.auth_config import AuthConfig

from src.authentication.oauth_flow import (
    OAuthFlow
)

from src.authentication.session_manager import (
    SessionManager
)



class AuthenticationService:
    """
    Application authentication coordinator.
    """


    def __init__(self):

        self.config = AuthConfig()


        self.oauth_flow = (
            OAuthFlow(
                self.config
            )
        )


        self.session_manager = (
            SessionManager()
        )



    def login(self):
        """
        Execute Salesforce authentication.

        Flow:

        AuthenticationService
                |
                ↓
            OAuthFlow
                |
                ↓
            Token Response
                |
                ↓
          Session Manager
        """


        token_response = (
            self.oauth_flow
            .authenticate()
        )


        self.session_manager.create_session(
            token_response
        )


        return (
            self.session_manager
            .get_session_info()
        )



    def logout(self):
        """
        Logout current Salesforce session.
        """


        self.session_manager.logout()



    def is_authenticated(self):
        """
        Check current session.
        """


        return (
            self.session_manager
            .is_authenticated()
        )