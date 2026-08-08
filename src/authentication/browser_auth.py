"""
Salesforce SQL Migration Tool

Module:
    browser_auth.py

Purpose:
    Launch Salesforce OAuth authentication
    using the system browser.

Architecture:
    External Browser OAuth Flow

Redirect:
    salesforcesqltool://oauth/callback
"""

from __future__ import annotations

import webbrowser


class BrowserAuthenticator:
    """
    Opens Salesforce OAuth authorization
    in the user's default browser.
    """

    def __init__(
        self,
        config
    ):

        self.config = config


    def authenticate(
        self,
        authorization_url: str
    ):
        """
        Open Salesforce login page.
        """

        print(
            "Opening Salesforce login in browser..."
        )


        return webbrowser.open(
            authorization_url,
            new=1,
            autoraise=True
        )
