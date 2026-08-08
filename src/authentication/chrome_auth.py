"""
Salesforce SQL Migration Tool

Module:
    chrome_auth.py

Purpose:
    Opens Salesforce OAuth login
    using the system Chrome browser.

Architecture:
    Single Process OAuth Flow

Redirect:
    salesforcesqltool://oauth/callback
"""


from __future__ import annotations


import webbrowser


from src.authentication.auth_config import AuthConfig
from src.authentication.oauth_client import OAuthClient
from src.authentication.pkce import PKCE

from src.authentication.callback_server import (
    CallbackServer
)



class ChromeAuthenticator:
    """
    Handles Salesforce authentication
    using Chrome.
    """



    def __init__(
        self,
        config: AuthConfig
    ):

        self.config = config


        self.oauth_client = OAuthClient(
            config
        )



    def authenticate(self):


        print(
            "Generating Salesforce OAuth URL..."
        )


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

                state=
                    state
            )
        )


        print(
            "Opening Chrome browser..."
        )


        print(
            authorization_url
        )


        callback_server = CallbackServer()


        callback_server.start()



        webbrowser.open(
            authorization_url
        )


        print(
            """
Waiting for Salesforce callback...

Complete login in Chrome.

Click Allow Access.

Waiting...
"""
        )


        callback_url = (
            callback_server.wait()
        )


        return {

            "callback_url":
                callback_url,


            "code_verifier":
                pkce["verifier"],


            "state":
                state
        }