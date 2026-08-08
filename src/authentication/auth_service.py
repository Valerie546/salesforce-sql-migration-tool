"""
Salesforce SQL Migration Tool

Module:
    auth_service.py
"""


from __future__ import annotations


from src.authentication.auth_config import (
    AuthConfig
)


from src.authentication.oauth_flow import (
    OAuthFlow
)

from src.authentication.oauth_callback import (
    OAuthCallback
)



class AuthService:
    """
    Authentication service layer.
    """



    def __init__(self):

        self.config = AuthConfig()



    def login(self):


        flow = OAuthFlow(
            self.config
        )


        return (
            flow.authenticate()
        )


    def inspect_callback(
        self,
        callback_url: str
    ) -> dict[str, str | None]:
        """Validate a startup callback without exchanging its code.

        Token exchange remains intentionally disabled until the custom protocol
        launch has been verified end-to-end.
        """

        return OAuthCallback().process(callback_url)

    def complete_callback(
        self,
        callback_url: str
    ) -> dict:
        """Exchange a validated Windows callback for a persistent session."""

        return OAuthFlow(self.config).complete_callback(callback_url)
