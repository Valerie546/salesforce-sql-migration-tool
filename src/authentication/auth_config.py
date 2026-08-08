"""
Salesforce SQL Migration Tool

Module:
    auth_config.py

Purpose:
    Central OAuth configuration.

Loads:
    - Salesforce client credentials
    - OAuth endpoints
    - Callback configuration
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]


load_dotenv(
    dotenv_path=PROJECT_ROOT / ".env"
)


class AuthConfig:


    def __init__(self):

        self.client_id = os.getenv(
            "SF_CLIENT_ID"
        )


        self.client_secret = os.getenv(
            "SF_CLIENT_SECRET"
        )


        self.login_url = os.getenv(
            "SF_LOGIN_URL",
            "https://login.salesforce.com"
        )


        self.callback_url = os.getenv(
            "SF_CALLBACK_URL",
            "salesforcesqltool://oauth/callback"
        )


        self.api_version = os.getenv(
            "SF_API_VERSION",
            "66.0"
        )


        self.scopes = (
            os.getenv(
                "SF_SCOPES",
                "api refresh_token offline_access"
            )
            .split()
        )


    def validate(self):

        missing = []


        if not self.client_id:
            missing.append(
                "SF_CLIENT_ID"
            )


        if not self.callback_url:
            missing.append(
                "SF_CALLBACK_URL"
            )


        if missing:

            raise RuntimeError(
                "Missing configuration: "
                + ", ".join(missing)
            )


        return True
