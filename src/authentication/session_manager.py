"""
Salesforce SQL Migration Tool

Module:
    session_manager.py

Purpose:
    Manages authenticated application sessions.

Responsibilities:
    - Maintain Salesforce login state
    - Provide current user session information
    - Handle logout
    - Coordinate token lifecycle


Does NOT:
    - Perform OAuth authentication
    - Generate PKCE values
    - Call Salesforce APIs

"""


from __future__ import annotations


from src.authentication.token_manager import (
    TokenManager
)




class SessionManager:
    """
    Salesforce application session manager.
    """



    def __init__(
        self,
        token_manager: TokenManager | None = None
    ):

        self.token_manager = (
            token_manager
            or
            TokenManager()
        )



    # --------------------------------------------------
    # Login Session
    # --------------------------------------------------

    def create_session(
        self,
        token_response: dict
    ):
        """
        Create authenticated session
        from Salesforce OAuth response.
        """


        self.token_manager.store_tokens(
            token_response
        )



    # --------------------------------------------------
    # Session Status
    # --------------------------------------------------

    def is_authenticated(
        self
    ):
        """
        Check if user is logged into Salesforce.
        """

        return (
            self.token_manager
            .is_authenticated()
        )



    # --------------------------------------------------
    # Current Access Token
    # --------------------------------------------------

    def get_access_token(
        self
    ):
        """
        Retrieve Salesforce access token.
        """

        return (
            self.token_manager
            .get_access_token()
        )



    # --------------------------------------------------
    # Salesforce Instance
    # --------------------------------------------------

    def get_instance_url(
        self
    ):
        """
        Retrieve Salesforce instance URL.
        """

        return (
            self.token_manager
            .get_instance_url()
        )



    # --------------------------------------------------
    # Logout
    # --------------------------------------------------

    def logout(
        self
    ):
        """
        End Salesforce session.
        """

        self.token_manager.clear()



    # --------------------------------------------------
    # Session Information
    # --------------------------------------------------

    def get_session_info(
        self
    ):
        """
        Return safe session information.
        """

        return (
            self.token_manager
            .status()
        )