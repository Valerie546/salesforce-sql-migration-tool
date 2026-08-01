"""
Salesforce SQL Migration Tool

Module:
    oauth_client.py

Purpose:
    Salesforce OAuth 2.0 communication layer.

Supports:
    - Vendor Managed Connected App
    - Customer Managed Connected App

Responsibilities:
    - Generate Salesforce authorization URL
    - Exchange authorization code for tokens
    - Refresh access tokens
    - Revoke tokens

Security:
    - OAuth 2.0 Authorization Code Flow
    - PKCE support
    - No password storage
"""

from __future__ import annotations

import requests
from urllib.parse import urlencode

from src.authentication.auth_config import (
    AuthConfig
)



class OAuthClient:
    """
    Salesforce OAuth client.

    Handles communication with Salesforce
    OAuth endpoints.
    """


    def __init__(
        self,
        config: AuthConfig
    ):
        """
        Initialize OAuth client.

        Args:
            config:
                Authentication configuration.
        """

        self.config = config



    # --------------------------------------------------
    # Salesforce OAuth Endpoints
    # --------------------------------------------------

    @property
    def authorization_endpoint(self):
        """
        Salesforce authorization endpoint.
        """

        return (
            f"{self.config.login_url}"
            "/services/oauth2/authorize"
        )



    @property
    def token_endpoint(self):
        """
        Salesforce token endpoint.
        """

        return (
            f"{self.config.login_url}"
            "/services/oauth2/token"
        )



    @property
    def revoke_endpoint(self):
        """
        Salesforce revoke endpoint.
        """

        return (
            f"{self.config.login_url}"
            "/services/oauth2/revoke"
        )



    # --------------------------------------------------
    # Validation
    # --------------------------------------------------

    def validate_configuration(self):
        """
        Validate OAuth configuration.

        The application cannot authenticate
        without a Salesforce OAuth client.

        """

        if not self.config.client_id:

            raise RuntimeError(
                """
Salesforce OAuth is not configured.

Missing Salesforce Client ID.

Configure the vendor managed
Connected App or enterprise
customer Connected App.
"""
            )



    # --------------------------------------------------
    # Authorization URL
    # --------------------------------------------------

    def build_authorization_url(
        self,
        redirect_uri: str,
        code_challenge: str,
        state: str
    ):
        """
        Build Salesforce login URL.

        Args:

            redirect_uri:
                Local callback URL.

            code_challenge:
                PKCE challenge.

            state:
                CSRF protection value.


        Returns:

            Salesforce OAuth URL
        """

        self.validate_configuration()


        params = {

            "response_type":
                "code",

            "client_id":
                self.config.client_id,

            "redirect_uri":
                redirect_uri,

            "scope":
                " ".join(
                    self.config.scopes
                ),

            "state":
                state,

            "code_challenge":
                code_challenge,

            "code_challenge_method":
                "S256"
        }


        return (
            f"{self.authorization_endpoint}?"
            f"{urlencode(params)}"
        )



    # --------------------------------------------------
    # Authorization Code Exchange
    # --------------------------------------------------

    def exchange_authorization_code(
        self,
        code: str,
        redirect_uri: str,
        code_verifier: str
    ):
        """
        Exchange Salesforce authorization code
        for access token.

        Args:

            code:
                Salesforce authorization code.

            redirect_uri:
                Callback URL.

            code_verifier:
                Original PKCE verifier.


        Returns:

            Salesforce token response.
        """

        self.validate_configuration()


        payload = {

            "grant_type":
                "authorization_code",

            "client_id":
                self.config.client_id,

            "code":
                code,

            "redirect_uri":
                redirect_uri,

            "code_verifier":
                code_verifier
        }


        # Only required for
        # confidential applications

        if self.config.client_secret:

            payload["client_secret"] = (
                self.config.client_secret
            )


        response = requests.post(

            self.token_endpoint,

            data=payload,

            timeout=30
        )


        response.raise_for_status()


        return response.json()



    # --------------------------------------------------
    # Refresh Token
    # --------------------------------------------------

    def refresh_token(
        self,
        refresh_token: str
    ):
        """
        Request a new access token.

        Args:

            refresh_token:
                Salesforce refresh token.


        Returns:

            New Salesforce token response.
        """

        self.validate_configuration()


        payload = {

            "grant_type":
                "refresh_token",

            "client_id":
                self.config.client_id,

            "refresh_token":
                refresh_token
        }


        if self.config.client_secret:

            payload["client_secret"] = (
                self.config.client_secret
            )


        response = requests.post(

            self.token_endpoint,

            data=payload,

            timeout=30
        )


        response.raise_for_status()


        return response.json()



    # --------------------------------------------------
    # Revoke Token
    # --------------------------------------------------

    def revoke_token(
        self,
        token: str
    ):
        """
        Revoke Salesforce OAuth token.

        Args:

            token:
                Access token or refresh token.

        Returns:

            Boolean success status.
        """

        response = requests.post(

            self.revoke_endpoint,

            data={
                "token": token
            },

            timeout=30
        )


        return response.status_code == 200