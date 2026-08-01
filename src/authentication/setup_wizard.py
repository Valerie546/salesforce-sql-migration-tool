"""
Salesforce SQL Migration Tool

Module:
    setup_wizard.py

Purpose:
    Handles first-time Salesforce OAuth configuration.

Responsibilities:
    - Detect missing OAuth configuration
    - Guide user through setup
    - Store Salesforce OAuth client configuration

Does NOT handle:
    - Authentication flow
    - Token exchange
    - Salesforce API calls

Used By:
    Application startup process
"""

from __future__ import annotations

import os
import webbrowser
from pathlib import Path


class SalesforceSetupWizard:
    """
    First-time Salesforce connection setup wizard.
    """

    CONNECTED_APP_URL = (
        "https://login.salesforce.com/"
        "lightning/setup/ConnectedApplication/home"
    )


    def __init__(self):

        self.env_file = Path(".env")



    def check_configuration(self) -> bool:
        """
        Check if Salesforce OAuth client exists.

        Returns:
            True if configured.
            False if missing.
        """

        client_id = os.getenv(
            "SF_CLIENT_ID",
            ""
        )

        return bool(client_id)



    def run(self):
        """
        Start setup wizard.
        """

        print(
            """
=========================================
 Salesforce SQL Migration Tool Setup
=========================================

Salesforce OAuth configuration is required
before authentication can continue.

Opening Salesforce Connected App setup...
"""
        )


        self.open_connected_app_setup()


        print(
            """
Create a Salesforce Connected App.

Required OAuth settings:

1. Enable OAuth Settings

2. Add Callback URL:

http://localhost:PORT/callback

(The application will provide the port.)

3. Add OAuth Scopes:

- Access and manage your data (api)
- Perform requests at any time (refresh_token, offline_access)

After creation:

Copy the Consumer Key.

Then add it to:

.env

SF_CLIENT_ID=<Consumer Key>

"""
        )



    def open_connected_app_setup(self):
        """
        Open Salesforce Connected App setup page.
        """

        webbrowser.open(
            self.CONNECTED_APP_URL
        )



    def save_client_id(
        self,
        client_id: str
    ):
        """
        Save Salesforce Client ID
        into .env file.

        Args:
            client_id:
                Salesforce Consumer Key.
        """

        if not self.env_file.exists():

            raise FileNotFoundError(
                ".env file not found"
            )


        lines = self.env_file.read_text().splitlines()


        updated = False


        new_lines = []


        for line in lines:

            if line.startswith(
                "SF_CLIENT_ID="
            ):

                new_lines.append(
                    f"SF_CLIENT_ID={client_id}"
                )

                updated = True

            else:

                new_lines.append(line)



        if not updated:

            new_lines.append(
                f"SF_CLIENT_ID={client_id}"
            )


        self.env_file.write_text(
            "\n".join(new_lines)
        )


        print(
            "Salesforce Client ID saved successfully."
        )