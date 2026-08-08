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
        "SQL Migration Tool"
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


    database_server = os.getenv("DB_SERVER", "localhost")


    database_name = os.getenv("DB_NAME", "")


    database_driver = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    database_trusted_connection = os.getenv("DB_TRUSTED_CONNECTION", "yes")
