"""
Salesforce SQL Migration Tool

Module:
    token_manager.py

Purpose:
    Manages Salesforce OAuth tokens.

Responsibilities:
    - Store authentication tokens
    - Provide access token
    - Provide refresh token
    - Manage authenticated state
    - Clear tokens during logout


Security:
    - Tokens are kept in memory
    - No plain text storage
    - No source control exposure

"""


from __future__ import annotations




class TokenManager:
    """
    Salesforce OAuth token manager.
    """



    def __init__(self):

        self._access_token = None

        self._refresh_token = None

        self._instance_url = None

        self._issued_at = None

        self._signature = None



    # --------------------------------------------------
    # Store Token Response
    # --------------------------------------------------

    def store_tokens(
        self,
        token_response: dict
    ):
        """
        Store Salesforce OAuth response.

        Expected Salesforce response:

        {
            access_token,
            refresh_token,
            instance_url,
            issued_at,
            signature
        }

        """


        self._access_token = (
            token_response.get(
                "access_token"
            )
        )


        self._refresh_token = (
            token_response.get(
                "refresh_token"
            )
        )


        self._instance_url = (
            token_response.get(
                "instance_url"
            )
        )


        self._issued_at = (
            token_response.get(
                "issued_at"
            )
        )


        self._signature = (
            token_response.get(
                "signature"
            )
        )



    # --------------------------------------------------
    # Access Token
    # --------------------------------------------------

    def get_access_token(
        self
    ):
        """
        Return current Salesforce access token.
        """

        return self._access_token



    # --------------------------------------------------
    # Refresh Token
    # --------------------------------------------------

    def get_refresh_token(
        self
    ):
        """
        Return Salesforce refresh token.
        """

        return self._refresh_token



    # --------------------------------------------------
    # Instance URL
    # --------------------------------------------------

    def get_instance_url(
        self
    ):
        """
        Return Salesforce instance URL.
        """

        return self._instance_url



    # --------------------------------------------------
    # Authentication Status
    # --------------------------------------------------

    def is_authenticated(
        self
    ):
        """
        Check whether application
        has an active Salesforce session.
        """

        return (
            self._access_token
            is not None
        )



    # --------------------------------------------------
    # Clear Session
    # --------------------------------------------------

    def clear(
        self
    ):
        """
        Remove authentication data.
        """


        self._access_token = None

        self._refresh_token = None

        self._instance_url = None

        self._issued_at = None

        self._signature = None



    # --------------------------------------------------
    # Debug Information
    # --------------------------------------------------

    def status(
        self
    ):
        """
        Safe session information.

        Does not expose tokens.
        """


        return {


            "authenticated":
                self.is_authenticated(),


            "instance_url":
                self._instance_url,


            "has_refresh_token":
                self._refresh_token is not None

        }