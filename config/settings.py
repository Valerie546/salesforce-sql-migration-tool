"""
Salesforce SQL Migration Tool

Module:
    settings.py

Purpose:
    Central application configuration management.

Responsibilities:
    - Load environment variables
    - Provide application settings
    - Provide Salesforce OAuth configuration
    - Provide database configuration

Security:
    Sensitive values are loaded from .env
    and never hardcoded.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv


# Load environment variables
load_dotenv()


class Config:
    """
    Central configuration class.
    """

    # --------------------------------------------------
    # Application
    # --------------------------------------------------

    app_name = os.getenv(
        "APP_NAME",
        "Salesforce SQL Migration Tool"
    )


    environment = os.getenv(
        "ENVIRONMENT",
        "development"
    )


    # --------------------------------------------------
    # Salesforce OAuth Configuration
    # --------------------------------------------------

    sf_login_url = os.getenv(
        "SF_LOGIN_URL",
        "https://login.salesforce.com"
    )


    sf_client_id = os.getenv(
        "SF_CLIENT_ID",
        ""
    )


    sf_callback_host = os.getenv(
        "SF_CALLBACK_HOST",
        "localhost"
    )


    sf_callback_port = int(
        os.getenv(
            "SF_CALLBACK_PORT",
            "0"
        )
    )


    sf_api_version = os.getenv(
        "SF_API_VERSION",
        "64.0"
    )


    sf_scopes = os.getenv(
        "SF_SCOPES",
        "api refresh_token offline_access"
    ).split()



    # --------------------------------------------------
    # Salesforce URLs
    # --------------------------------------------------

    @classmethod
    def oauth_authorize_url(cls):

        return (
            f"{cls.sf_login_url}"
            "/services/oauth2/authorize"
        )


    @classmethod
    def oauth_token_url(cls):

        return (
            f"{cls.sf_login_url}"
            "/services/oauth2/token"
        )



    # --------------------------------------------------
    # Database Configuration
    # --------------------------------------------------

    database_type = os.getenv(
        "DATABASE_TYPE",
        "sqlserver"
    )


    database_server = os.getenv(
        "DATABASE_SERVER",
        ""
    )


    database_name = os.getenv(
        "DATABASE_NAME",
        ""
    )


    database_username = os.getenv(
        "DATABASE_USERNAME",
        ""
    )


    database_password = os.getenv(
        "DATABASE_PASSWORD",
        ""
    )


    database_driver = os.getenv(
        "DATABASE_DRIVER",
        "ODBC Driver 17 for SQL Server"
    )