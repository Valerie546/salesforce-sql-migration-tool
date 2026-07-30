"""
Application Configuration Manager.

Loads environment variables and exposes application settings.
"""

import os
from pathlib import Path
from dotenv import load_dotenv


# =========================================================
# LOAD ENVIRONMENT VARIABLES
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

ENV_FILE = BASE_DIR / ".env"

load_dotenv(ENV_FILE)


# =========================================================
# CONFIGURATION CLASS
# =========================================================

class Config:
    """
    Central application configuration.
    """

    # =====================================================
    # APPLICATION
    # =====================================================

    app_name = os.getenv(
        "APP_NAME",
        "Salesforce SQL Migration Tool"
    )

    app_version = os.getenv(
        "APP_VERSION",
        "1.0.0"
    )

    environment = os.getenv(
        "ENVIRONMENT",
        "Development"
    )


    # =====================================================
    # DATABASE - SQL SERVER
    # =====================================================

    db_server = os.getenv(
        "DB_SERVER",
        "localhost"
    )

    db_name = os.getenv(
        "DB_NAME",
        "SalesforceMigrationDB"
    )

    db_driver = os.getenv(
        "DB_DRIVER",
        "ODBC Driver 18 for SQL Server"
    )

    db_trusted_connection = os.getenv(
        "DB_TRUSTED_CONNECTION",
        "yes"
    )

    db_encrypt = os.getenv(
        "DB_ENCRYPT",
        "no"
    )

    db_trust_server_certificate = os.getenv(
        "DB_TRUST_SERVER_CERTIFICATE",
        "yes"
    )


    # =====================================================
    # SALESFORCE CONNECTION
    # =====================================================

    sf_login_url = os.getenv(
        "SF_LOGIN_URL",
        "https://login.salesforce.com"
    )


    # OAuth Client ID
    #
    # Initially empty.
    # Later populated automatically by setup wizard.
    #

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
            0
        )
    )


    sf_scopes = os.getenv(
        "SF_SCOPES",
        "api refresh_token offline_access"
    )


    # =====================================================
    # SALESFORCE API
    # =====================================================

    sf_api_version = os.getenv(
        "SF_API_VERSION",
        "64.0"
    )


    # =====================================================
    # BULK API
    # =====================================================

    sf_use_bulk_api = (
        os.getenv(
            "SF_USE_BULK_API",
            "True"
        ).lower()
        == "true"
    )


    sf_batch_size = int(
        os.getenv(
            "SF_BATCH_SIZE",
            10000
        )
    )


    # =====================================================
    # SECURITY
    # =====================================================

    verify_ssl = (
        os.getenv(
            "VERIFY_SSL",
            "True"
        ).lower()
        == "true"
    )


    # =====================================================
    # LOGGING
    # =====================================================

    log_level = os.getenv(
        "LOG_LEVEL",
        "INFO"
    )


    log_file = os.getenv(
        "LOG_FILE",
        "logs/app.log"
    )


    # =====================================================
    # HELPER METHODS
    # =====================================================

    @classmethod
    def validate_salesforce_config(cls):
        """
        Validate Salesforce OAuth configuration.
        """

        if not cls.sf_client_id:

            raise RuntimeError(
                """
Salesforce OAuth is not configured.

Please run the Salesforce SQL Tool setup wizard.
"""
            )


    @classmethod
    def get_database_connection_string(cls):
        """
        Build SQL Server connection string.
        """

        return (
            f"DRIVER={{{cls.db_driver}}};"
            f"SERVER={cls.db_server};"
            f"DATABASE={cls.db_name};"
            f"Trusted_Connection={cls.db_trusted_connection};"
            f"Encrypt={cls.db_encrypt};"
            f"TrustServerCertificate={cls.db_trust_server_certificate};"
        )


# =========================================================
# EXPORT INSTANCE
# =========================================================

config = Config()