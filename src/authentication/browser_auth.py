"""
Salesforce SQL Migration Tool

Module:
    browser_auth.py

Purpose:
    Handles Salesforce browser OAuth authentication.

Uses:
    OAuth 2.0 Authorization Code Flow
    PKCE
    Windows Custom URL Protocol

Responsibilities:
    - Generate PKCE
    - Build Salesforce login URL
    - Open browser
    - Wait for protocol callback

Does NOT:
    - Exchange tokens
    - Store sessions
"""


from __future__ import annotations

import webbrowser

from src.authentication.auth_config import AuthConfig
from src.authentication.oauth_client import OAuthClient
from src.authentication.pkce import PKCE


class BrowserAuthenticator:


    def __init__(
        self,
        config: AuthConfig
    ):

        self.config = config

        self.oauth_client = OAuthClient(
            config
        )


    def authenticate(self):

        pkce = (
            PKCE.generate_pkce_pair()
        )


        state = (
            PKCE.generate_state()
        )


        authorization_url = (
            self.oauth_client
            .build_authorization_url(
                redirect_uri=
                    self.config.callback_url,

                code_challenge=
                    pkce["challenge"],

                state=state
            )
        )


        print(
            "\nOpening Salesforce Login..."
        )


        print(
            authorization_url
        )


        webbrowser.open(
            authorization_url
        )


        print(
            """
Waiting for Salesforce callback...

After login Salesforce will call:

salesforcesqltool://oauth/callback
"""
        )


        # Temporary placeholder
        # Protocol handler will provide this later

        raise RuntimeError(
            "Waiting for Windows protocol callback implementation."
        )