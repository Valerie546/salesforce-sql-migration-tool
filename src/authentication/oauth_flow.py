"""Salesforce OAuth authorization flow using the system browser."""

from __future__ import annotations

import json
from pathlib import Path

from src.authentication.auth_config import AuthConfig
from src.authentication.browser_auth import BrowserAuthenticator
from src.authentication.oauth_client import OAuthClient
from src.authentication.pkce import PKCE
from src.authentication.token_manager import TokenManager
from src.authentication.oauth_callback import OAuthCallback


class OAuthFlow:
    """Start an OAuth authorization-code flow outside the Qt application."""

    def __init__(self, config: AuthConfig):
        self.config = config
        self.oauth_client = OAuthClient(config)
        self.browser_authenticator = BrowserAuthenticator(config)
        self.token_manager = TokenManager()

    def authenticate(self) -> dict[str, str | bool]:
        """Open Salesforce authorization in the user's real system browser."""

        self.config.validate()
        pkce = PKCE.generate_pkce_pair()
        state = PKCE.generate_state()
        authorization_url = self.oauth_client.build_authorization_url(
            redirect_uri=self.config.callback_url,
            code_challenge=pkce["challenge"],
            state=state,
        )
        self._pending_path().parent.mkdir(parents=True, exist_ok=True)
        self._pending_path().write_text(json.dumps({"state": state, "code_verifier": pkce["verifier"]}), encoding="utf-8")
        opened = self.browser_authenticator.authenticate(authorization_url)
        if not opened:
            raise RuntimeError(
                "Windows could not open the default browser for Salesforce sign-in."
            )

        # The protocol callback starts a new process. Token exchange remains a
        # separate lifecycle step until callback state is persisted securely.
        return {"waiting": True, "state": state, "code_verifier": pkce["verifier"]}

    def complete_callback(self, callback_url: str) -> dict:
        """Validate the callback state, exchange its code, and persist tokens."""
        callback = OAuthCallback().process(callback_url)
        try:
            pending = json.loads(self._pending_path().read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise RuntimeError("No pending Salesforce login was found. Start sign-in again.") from error
        if callback["state"] != pending.get("state"):
            raise RuntimeError("OAuth state validation failed. Start sign-in again.")
        response = self.oauth_client.exchange_authorization_code(callback["code"], self.config.callback_url, pending["code_verifier"])
        self.token_manager.store_tokens(response)
        self._pending_path().unlink(missing_ok=True)
        return self.token_manager.status()

    @staticmethod
    def _pending_path() -> Path:
        return Path(__file__).resolve().parents[2] / "data" / "oauth_pending.json"
